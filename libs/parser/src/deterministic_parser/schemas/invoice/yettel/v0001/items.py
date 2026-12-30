"""Reads the table of the items of a phone number.

The letters of its lines tell what they are: the name of a group and a classification have those of the header, and an
item has others. A line below an item in the letters of the item is the rest of its name.
"""

import re
from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.claims import unexpected
from deterministic_parser.schemas.invoice.yettel.v0001.periods import check_period
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    SMALL,
    TABLE,
    is_text,
    make_columns,
    split_row,
    starts_at,
)
from deterministic_parser.schemas.invoice.yettel.v0001.records import Amounts, ItemRecord, Quantity, TaxGroup
from deterministic_parser.schemas.invoice.yettel.v0001.rows import make_header, missing, read_all
from deterministic_parser.schemas.invoice.yettel.v0001.values import (
    CLASSIFICATION,
    parse_amount,
    parse_count,
    parse_days,
    parse_month,
    parse_quantity,
    parse_rate,
    parse_unit,
    parse_unit_price,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from deterministic_parser.schema import Fields, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.places import Cells
    from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows

TEXT_END = 170
# Only the total has no other text on its left.
PRICE_LEFT = 356
TOTAL_TEXT_END = 400
HEADER = make_header(
    3,
    {
        TEXT_END: labels.DESCRIPTION,
        234: labels.ITEM_PERIOD,
        268: labels.CALLS,
        311: labels.QUANTITY,
        356: labels.UNIT,
        430: labels.VAT_RATE,
    },
    {395: labels.UNIT_PRICE, 475: labels.NET, 525: labels.VAT, 600: labels.TOTAL},
)
NAME = "name"
ITEM = make_columns(
    {NAME: (TEXT_END, TABLE), "period": (234, 184.2), "unit": (352, 321.1)},
    {
        "calls": (268, 261.8),
        "quantity": (311, 307),
        "unit_price": (396, 393.2),
        "vat_rate": (412, 409.4),
        "net": (472, 463.1),
        "vat": (522, 516.8),
        "gross": (600, 569),
    },
)
TOTAL_ROW = make_columns(
    {NAME: (TOTAL_TEXT_END, TABLE)},
    {"net": (472, 463.1), "vat": (522, 516.8), "gross": (600, 569)},
)


class ItemTable:
    """Reads the items of one phone number."""

    def __init__(self, rows: Rows, phone: Fields) -> None:
        """Takes the lines and the fields of the phone number."""
        self.items: list[ItemRecord] = []
        self._rows = rows
        self._claims = rows.claims
        self._phone = phone
        self._label_fonts: frozenset[str] = frozenset()
        self._group: Fields | None = None
        self._classification: Text | None = None
        # Whether a name of a group or a classification has nothing below it yet.
        self._is_open = False

    def read(self) -> Amounts:
        """Reads all groups down to the total, which it returns."""
        header = self._rows.upcoming
        self._rows.take_header(HEADER)
        self._label_fonts = header.fonts if header else frozenset()
        while True:
            line = self._take_line()
            if line.within(left=TEXT_END, right=PRICE_LEFT):
                self._read_item(line)
            elif line.within(left=PRICE_LEFT):
                return self._read_total(line)
            else:
                self._read_heading(line)

    def _take_line(self) -> Text:
        if self._rows.is_new_page:
            self._rows.take_header(HEADER)
        return self._rows.take()

    def _read_heading(self, line: Text) -> None:
        if not _is_name(line):
            raise unexpected(line)
        is_label = line.fonts == self._label_fonts
        if is_label and re.fullmatch(CLASSIFICATION, line.text):
            self._start_classification(line)
        elif is_label:
            self._start_group(line)
        else:
            self._read_no_fees(line)

    def _start_group(self, line: Text) -> None:
        if self._is_open:
            raise unexpected(line)
        self._is_open = True
        self._classification = None
        self._group = self._phone.add_row("groups")
        self._claims.texts.free(self._group, NAME, line)

    def _start_classification(self, line: Text) -> None:
        if self._is_open and self._classification:
            raise unexpected(line)
        self._is_open = True
        self._classification = line
        if self._group is None:
            self._group = self._phone.add_row("groups")
            message = f'No group stands above "{line.text}", although every item has one.'
            self._claims.document.warn("group_missing", message, line)

    def _read_no_fees(self, line: Text) -> None:
        """Claims the sentence below a group without items."""
        if self._classification or not self._is_open:
            raise unexpected(line)
        self._claims.require(line, labels.NO_FEES)
        self._is_open = False

    def _read_item(self, line: Text) -> None:
        cells = split_row(line, ITEM)
        classification = self._classification
        if cells is None or classification is None or self._group is None:
            raise unexpected(line)
        first = cells[NAME]
        # The letters of a label would not tell where the name ends.
        if first.fonts & self._label_fonts:
            raise unexpected(first)
        item = self._group.add_row("items")
        rest = _take_rest(self._rows, first)
        self._claims.texts.item(item, first, *rest)
        if self._is_open:
            item.read("classification", classification)
        else:
            item.derive("classification", classification.text)
        self._is_open = False
        record = _read_numbers(self._claims, item, cells, line, classification.text)
        self.items.append(record)

    def _read_total(self, line: Text) -> Amounts:
        cells = split_row(line, TOTAL_ROW)
        if self._is_open or cells is None:
            raise unexpected(line)
        self._claims.require(cells[NAME], labels.TOTAL)
        return read_all(self._phone, cells, "items_{}", parse_amount)


def _take_rest(rows: Rows, name: Text) -> list[Text]:
    """Takes the lines below an item with nothing but text in the same letters."""
    rest = []
    while _is_rest(rows.upcoming, name) and not rows.is_new_page:
        rest.append(rows.take())
    return rest


def _is_rest(line: Text | None, name: Text) -> bool:
    # The sentence below a group without items has the same letters.
    if line is None or labels.NO_FEES.is_known(line.text):
        return False
    return _is_name(line) and line.fonts == name.fonts


def _is_name(line: Text) -> bool:
    """Tells whether a line has only a text in the first column."""
    is_in_place = is_text(line, SMALL) and starts_at(line, TABLE)
    return is_in_place and line.right <= TEXT_END


def _read_numbers(claims: Claims, item: Fields, cells: Cells, line: Text, classification: str) -> ItemRecord:
    """Reads all columns but the name."""
    _read_texts(item, cells)
    claims.texts.unit(cells["unit"])
    quantity = _read_quantity(item, cells["quantity"])
    price = item.read("unit_price", cells["unit_price"], convert=parse_unit_price)
    rate = item.read("vat_rate", cells["vat_rate"], convert=parse_rate)
    if quantity is None or price is None or rate is None:
        raise missing(cells.values())
    if not price:
        warn_about_quantity(claims.document, cells["quantity"])
    check_period(claims, cells["period"], quantity.number if quantity.month_days else None)
    amounts = read_all(item, cells, "{}", parse_amount)
    return ItemRecord(line, quantity, price, TaxGroup(rate, classification), amounts)


def _read_texts(item: Fields, cells: Cells) -> None:
    """Reads the period, the unit and the number of calls, which is the only one that can be missing."""
    period = item.read("period", cells["period"], convert=parse_days)
    unit = item.read("unit", cells["unit"], convert=parse_unit)
    calls = item.read("calls", cells["calls"], convert=parse_count)
    has_calls = bool(calls) or not cells["calls"]
    if not (period and unit and has_calls):
        raise missing(cells.values())


def _read_quantity(item: Fields, cell: Text) -> Quantity | None:
    """Reads a quantity, or the days of a month such as "12/31"."""
    month = cell.search("(?<=^[0-9]{2})/[0-9]{2}$") if cell else None
    if month is None:
        number = item.read("quantity", cell, convert=parse_quantity)
        return None if number is None else Quantity(number)
    days = item.read("quantity", cell.leave_out(month), convert=Decimal)
    length = item.read("month_days", month, convert=parse_month)
    is_part = days and length and days <= length
    return Quantity(days, length) if days and is_part else None
