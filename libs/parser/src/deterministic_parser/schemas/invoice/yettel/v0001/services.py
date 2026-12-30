"""Reads the fees of the phone numbers, each with a table of its items and one of its sums."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.amounts import read_change
from deterministic_parser.schemas.invoice.yettel.v0001.claims import unexpected
from deterministic_parser.schemas.invoice.yettel.v0001.items import ItemTable
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    HEADING,
    SUBHEADING,
    TABLE,
    USUAL,
    is_text,
    make_columns,
    starts_at,
)
from deterministic_parser.schemas.invoice.yettel.v0001.records import Advance, Phone, TaxGroup
from deterministic_parser.schemas.invoice.yettel.v0001.rows import make_header, missing, read_all
from deterministic_parser.schemas.invoice.yettel.v0001.values import (
    PHONE_NUMBER,
    RATE,
    parse_amount,
    parse_phone_number,
    parse_rate,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Fields, Label, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.records import Amounts
    from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows

SUMS_TEXT_END = 400
SUMS_HEADER = make_header(
    2,
    {SUMS_TEXT_END: labels.DESCRIPTION},
    {475: labels.NET, 525: labels.VAT, 600: labels.TOTAL},
)
SUMS = make_columns(
    {"text": (SUMS_TEXT_END, TABLE)},
    {"net": (475, 466.2), "vat": (525, 515.5), "gross": (600, 570)},
)


def take_heading(rows: Rows, label: Label, size: float = USUAL) -> None:
    """Claims the heading of a table or of a chapter."""
    line = rows.take()
    if not is_heading(line, size):
        raise unexpected(line)
    rows.claims.require(line, label)


def is_heading(line: Text, size: float = USUAL) -> bool:
    """Tells whether a line has the size and the place of a heading."""
    return is_text(line, size) and starts_at(line, HEADING)


def is_phone_heading(line: Text | None) -> bool:
    """Tells whether a line is the heading of a phone number, the only one with digits at its end."""
    if line is None or not is_heading(line):
        return False
    return line.search(f" {PHONE_NUMBER}$") is not None


def read_phones(rows: Rows) -> list[Phone]:
    """Reads all phone numbers, of which there is at least one."""
    phones: list[Phone] = []
    while not phones or is_phone_heading(rows.upcoming):
        phone = _read_phone(rows)
        if phone.number in {other.number for other in phones}:
            message = f"The phone number {phone.number} has two parts"
            raise SchemaError(message)
        phones.append(phone)
    return phones


def _read_phone(rows: Rows) -> Phone:
    line = rows.take()
    number = line.search(f"(?<= ){PHONE_NUMBER}$")
    if number is None or not is_phone_heading(line):
        raise unexpected(line)
    rows.claims.require(line.leave_out(number), labels.MOBILE_NUMBER)
    fields = rows.claims.document.data.add_row("phone_numbers")
    fields.read("number", number, convert=parse_phone_number)
    take_heading(rows, labels.TELECOM, SUBHEADING)
    table = ItemTable(rows, fields)
    items_total = table.read()
    page = rows.page
    take_heading(rows, labels.ALL_FEES, SUBHEADING)
    rows.take_header(SUMS_HEADER)
    cells = rows.take_labelled(SUMS, labels.TELECOM, SUMS_HEADER)
    telecom = read_all(fields, cells, "telecom_{}", parse_amount)
    changes, fees = _read_sums(rows, fields, number.text)
    return Phone(
        fields=fields,
        number=number.text,
        page=page,
        items=table.items,
        items_total=items_total,
        telecom=telecom,
        changes=changes,
        fees=fees,
        advances=_read_advances(rows, fields),
    )


def _read_sums(rows: Rows, fields: Fields, number: str) -> tuple[Sequence[Amounts], Amounts]:
    """Reads the changes and the total, which has the phone number in front of its label."""
    changes: list[Amounts] = []
    while True:
        cells = rows.take_cells(SUMS, SUMS_HEADER)
        printed = cells["text"].search(f"^{PHONE_NUMBER}(?= )")
        if printed:
            rows.claims.require_repeated(printed, number)
            rows.claims.require(cells["text"].leave_out(printed), labels.NUMBER_FEES)
            return changes, read_all(fields, cells, "fees_{}", parse_amount)
        changes.append(read_change(rows.claims, fields, cells, parse_amount))


def _read_advances(rows: Rows, fields: Fields) -> list[Advance]:
    """Reads what is left of each advance, which stands below the total."""
    advances = []
    while rows.upcoming and rows.upcoming.left >= TABLE - 1:
        cells = rows.take_cells(SUMS, SUMS_HEADER)
        text = cells["text"]
        rate = _find_rate(text)
        if rate is None:
            raise missing(cells.values())
        advance = fields.add_row("advance_left")
        advance.read("description", text)
        amounts = read_all(advance, cells, "{}", parse_amount)
        advances.append(Advance(TaxGroup(rate, ""), amounts))
    return advances


def _find_rate(text: Text) -> Decimal | None:
    """Finds the rate of the VAT, which stands in brackets behind a known label."""
    label = text.search("^[^(]+(?= [(])")
    if label is None or not labels.ADVANCE_LEFT.is_known(label.text):
        return None
    rate = text.search(f"(?<=[(]){RATE}(?=%)")
    return parse_rate(rate.text) if rate else None
