"""Reads the three rows below the table: the net sum, the tax and the total."""

from itertools import product
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.digistore24.v0001.amounts import (
    NUMBER,
    parse_money,
    parse_percentage,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import LINE, is_row_place
from deterministic_parser.schemas.invoice.digistore24.v0001.labels import KINDS, NET_SUM, TAX, TOTAL, TOTAL_LABELS
from deterministic_parser.schemas.sums import ItemAmounts, Sums

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.digistore24.v0001.labels import Kind

ROWS: Mapping[str, Label] = MappingProxyType({"net_sum": NET_SUM, "total": TOTAL})
AMOUNT = rf"(?<=\s)[A-Z]{{3}} {NUMBER}$"
RATE = r"(?<=\()[^()]*%(?=\):$)"
# The marks around the rate, and not those in the name of a country.
MARKS = ((r"\((?=[^()]*%\):$)", "("), (r"\):$", "):"))
BEFORE_RATE = r"^[\s\S]+(?=\s\([^()]*%\):$)"
TAX_WORD = r"^VAT(?=\s)"
COUNTRY = r"(?<=^VAT\s)[\s\S]+(?=\s\([^()]*%\):$)"
# In units of the usual font size. One empty line is above the totals.
TOTALS_DISTANCE = 2 * LINE
# A line of a label can end this far before the edge although the next word had no space.
SPACE_LEFT = 0.5
ROW_COUNT = 3


class Row(NamedTuple):
    """The lines of a label, and the amount beside the first one."""

    labels: list[Text]
    amount: Text
    money: Money

    @property
    def end(self) -> float:
        """The right edge of the label."""
        return self.labels[0].right

    @property
    def number(self) -> Decimal:
        """The amount without its currency."""
        return self.money.amount

    @property
    def line_count(self) -> int:
        """The number of its lines."""
        return len(self.labels)

    @property
    def is_complete(self) -> bool:
        """Tells whether the label has its colon, which is at the end of its last line."""
        return self.labels[-1].text.endswith(":")


class TotalRows(NamedTuple):
    """The three rows."""

    net: Row
    tax: Row
    total: Row

    @property
    def currency(self) -> str:
        """The currency of the total."""
        return self.total.money.currency

    @property
    def line_count(self) -> int:
        """The number of all lines."""
        return self.net.line_count + self.tax.line_count + self.total.line_count

    @property
    def last_line(self) -> Text:
        """The line of the total."""
        return self.total.labels[-1]

    @property
    def is_foreign(self) -> bool:
        """Tells whether no label is known, while there is an amount that can tell what the rows are."""
        labels = [row.labels[0] for row in self]
        pairs = product(labels, TOTAL_LABELS)
        known = [label for printed, label in pairs if printed.find_words(label)]
        return self.total.number != 0 and not known


def find_first_total(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the first line that has only a label with a colon and an amount."""
    for place, line in enumerate(lines):
        row = _find_row(frame, line)
        if row and row.is_complete:
            return place
    message = "The totals are missing"
    raise SchemaError(message)


def find_totals(frame: Frame, above: Text, lines: Sequence[Text]) -> TotalRows:
    """Finds the rows. Another number of rows is not certain."""
    rows: list[Row] = []
    for line in lines:
        is_near = is_row_place(frame, above, line, LINE if rows else TOTALS_DISTANCE)
        if not is_near or not _add_line(frame, rows, line):
            break
        above = line
    if len(rows) != ROW_COUNT or not _are_alike(frame, rows):
        message = "The totals are not as expected"
        raise SchemaError(message)
    return TotalRows(*rows)


def read_totals(document: Document, rows: TotalRows, items: Sequence[ItemAmounts], discount: Decimal) -> None:
    """Reads the rows, and warns if the amounts do not add up."""
    page = document.pages[rows.tax.amount.page - 1]
    tax_label = page.pick(rows.tax.labels)
    rate = tax_label.search(RATE)
    number = parse_percentage(rate.text) if rate else None
    if rate is None or number is None:
        return
    # The net sum is printed below the discount, so the discount is one of the amounts that are added up to it.
    added = [*items, ItemAmounts(None, None, discount)]
    sums = Sums(added, rows.total.number, rows.total.money.usual_decimals)
    amounts = {
        "subtotal": rows.net.number,
        "tax_rate": number,
        "tax": rows.tax.number,
    }
    mistakes = [*sums.find_item_mistakes(), *sums.find_mistakes(amounts)]
    # In another language no label is known. Then the amounts tell what they are, if they add up.
    is_foreign = not mistakes and rows.is_foreign
    _read_row(document, "net_sum", rows.net, is_foreign=is_foreign)
    _read_row(document, "total", rows.total, is_foreign=is_foreign)
    document.data.derive("currency", rows.currency)
    if _read_tax_label(document, tax_label, rate, is_foreign=is_foreign):
        _read_amount(document, "tax", rows.tax)
    for mistake in mistakes:
        document.warn(*mistake)


def warn_about_kind(document: Document, kind: Kind | None, rows: TotalRows) -> None:
    """Warns if the title says something else than the labels of the totals. A label that is not known says nothing."""
    printed = {row.labels[0].text for row in rows}
    others = [other for other in KINDS if kind not in {None, other}]
    wordings = [wording for other in others for wording in (other.net_sum, other.total)]
    if printed.intersection(wordings):
        message = "The title and the labels of the totals belong to different kinds of documents."
        document.warn("kinds_differ", message, rows.last_line.page)


def _add_line(frame: Frame, rows: list[Row], line: Text) -> bool:
    """Adds a line as a row, or to the label of the row above it, and tells whether it is one of them."""
    row = _find_row(frame, line)
    if row:
        rows.append(row)
    elif rows and _continues(frame, rows[-1], line):
        rows[-1].labels.append(line)
    else:
        return False
    return True


def _are_alike(frame: Frame, rows: Sequence[Row]) -> bool:
    """Tells whether the labels are complete and end at the same place, and all amounts have the same currency."""
    end = rows[0].end
    is_aligned = all(frame.is_same(row.end, end) for row in rows)
    currencies = {row.money.currency for row in rows}
    are_complete = [row.is_complete for row in rows]
    return is_aligned and len(currencies) == 1 and all(are_complete)


def _find_row(frame: Frame, line: Text) -> Row | None:
    amount = line.search(AMOUNT)
    if amount is None or not frame.reaches_end(line):
        return None
    label = line.within(right=amount.left)
    money = parse_money(amount.text)
    if money is None or not label.is_single:
        return None
    return Row([label], amount, money)


def _continues(frame: Frame, row: Row, line: Text) -> bool:
    """Tells whether a line continues the label above it, which had no space for the next word."""
    before = row.labels[-1]
    if line.page != before.page or not frame.is_single(line):
        return False
    if not frame.is_same(line.right, before.right):
        return False
    width = (before.right - frame.left) / frame.unit
    return frame.is_wrapped(before, line, width - SPACE_LEFT)


def _read_row(document: Document, name: str, row: Row, *, is_foreign: bool) -> None:
    claim = document.label_by_place if is_foreign else document.label
    if claim(row.labels[0], ROWS[name]):
        _read_amount(document, name, row)


def _read_tax_label(document: Document, label: Text, rate: Text, *, is_foreign: bool) -> bool:
    """Reads a label such as `VAT Sampleland (8.25%):`, whose country may be missing."""
    if is_foreign:
        # Nobody knows where the country starts in it.
        is_accepted = document.label_by_place(label.search(BEFORE_RATE), TAX)
    else:
        is_accepted = document.label(label.search(TAX_WORD), TAX)
    if not is_accepted:
        return False
    if not is_foreign:
        document.data.read("tax_country", label.search(COUNTRY))
    document.data.read("tax_rate", rate, convert=parse_percentage)
    for pattern, mark in MARKS:
        found = label.search(pattern)
        if found:
            document.fixed_text(found, mark)
    return True


def _read_amount(document: Document, name: str, row: Row) -> None:
    document.data.read(name, row.amount, convert=lambda _: row.number)
