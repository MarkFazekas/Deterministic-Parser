"""Reads what is above the table: two rows of labels with their values, and the row of the buyer."""

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.linkedin.v0001 import labels
from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import (
    parse_code,
    parse_date,
    parse_email,
    parse_frequency,
    parse_payment_method,
)
from deterministic_parser.schemas.invoice.linkedin.v0001.frame import SUMMARY_SIZE, is_below, is_text
from deterministic_parser.schemas.invoice.linkedin.v0001.label_rows import ends_above, find_cells, find_top
from deterministic_parser.schemas.invoice.linkedin.v0001.parties import BUYER_LABELS, find_parties_top, read_parties
from deterministic_parser.schemas.invoice.linkedin.v0001.wrapping import is_wrapped, join_code

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.linkedin.v0001.label_rows import Cell
    from deterministic_parser.schemas.invoice.linkedin.v0001.sheets import Sheet

    Answer = str | date | Decimal
    Convert = Callable[[str], Answer | None]

# From the last line of a row to the labels of the next one.
FIRST_GAP = 71.7
SECOND_GAP = 60.3
SUMMARY_LEFT = 20.25
SUMMARY_TO_HEADERS = 35.7


class Field(NamedTuple):
    """A label with a value that has a form of its own."""

    label: Label
    name: str
    convert: Convert
    # A code has no spaces, so it is joined if it is broken.
    is_code: bool = True


Row = tuple[Field, ...]
FIRST_ROW = (
    Field(labels.EFFECTIVE_DATE, "effective_date", parse_date),
    Field(labels.TRANSACTION_ID, "transaction_id", parse_code),
    Field(labels.INVOICE_NUMBER, "invoice_number", parse_code),
    Field(labels.EMAIL, "buyer_email", parse_email),
)


def read_top(document: Document, sheets: Sequence[Sheet], headers: Text, currency: Currency) -> Decimal | None:
    """Reads what is above the table, and returns the amount. If it fills the first page, the table starts below it."""
    lines = [line for sheet in sheets for line in sheet.body.lines]
    above = lines[lines.index(headers) - 1]
    is_summary = is_text(above, SUMMARY_LEFT, SUMMARY_SIZE) and is_below(above, headers, SUMMARY_TO_HEADERS)
    if not is_summary or not document.label(above, labels.SUMMARY):
        return None
    first = sheets[0].body
    if above.page != first.page:
        return _read_rows(document, first, None, currency)
    return _read_rows(document, first.within(bottom=above.top), above, currency)


def _read_rows(document: Document, region: Text, summary: Text | None, currency: Currency) -> Decimal | None:
    """Reads the three rows. One stays a leftover if the next one is not at its place below it."""
    second_row = (
        Field(labels.AMOUNT, "amount", currency.parse),
        Field(labels.TRANSACTION_DATE, "transaction_date", parse_date),
        Field(labels.FREQUENCY, "billing_frequency", parse_frequency),
        Field(labels.PAYMENT_METHOD, "payment_method", parse_payment_method, is_code=False),
    )
    top = find_top(region, _list_labels(second_row))
    if top is None:
        return None
    _read_row(document, FIRST_ROW, region.within(bottom=top), top - FIRST_GAP)
    below = region.within(top=top)
    end = find_top(below, BUYER_LABELS) or find_parties_top(below)
    if end is None:
        return _read_row(document, second_row, below, None)
    read_parties(document, below.within(top=end), end, summary)
    return _read_row(document, second_row, below.within(bottom=end), end - SECOND_GAP)


def _list_labels(row: Row) -> list[Label]:
    return [field.label for field in row]


def _read_row(document: Document, row: Row, region: Text, last_top: float | None) -> Decimal | None:
    """Reads the values of a row, whose last line has to be at a place that the next row tells.

    Returns the amount if the row has one.
    """
    cells = find_cells(region, _list_labels(row))
    if not cells or (last_top is not None and not ends_above(cells, last_top)):
        return None
    fields = {field.label: field for field in row}
    amount = None
    for cell in cells:
        answer = _read_value(document, fields[cell.label], cell)
        if answer is not None:
            document.label(cell.wording, cell.label)
        if isinstance(answer, Decimal):
            amount = answer
    return amount


def _read_value(document: Document, field: Field, cell: Cell) -> Answer | None:
    if not cell.has_value or not is_wrapped(cell.lines, cell.right):
        return None
    read = partial(document.data.read, field.name, *cell.lines)
    if not field.is_code:
        return read(convert=field.convert)
    code = join_code(cell.lines, cell.right) or ""
    # The lines are read, but the field has the joined text.
    return read(convert=lambda _: field.convert(code))
