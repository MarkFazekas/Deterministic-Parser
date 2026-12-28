"""Reads the payments and the payments due, whose rows have the same three columns."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.shift_network.v0001.amounts import parse_amount
from deterministic_parser.schemas.invoice.shift_network.v0001.dates import parse_short_date
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import END, LABELS, NARROWEST_GAP
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import contains_label, has_unknown_label
from deterministic_parser.schemas.invoice.shift_network.v0001.rows import cut_amount
from deterministic_parser.schemas.sums import ZERO

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.shift_network.v0001.rows import Amount, Currency

# In units of the usual font size.
DESCRIPTION_START = 16.099
# A description that is shorter than this always fits in one line.
DESCRIPTION_WIDTH = 26.5


class Row(NamedTuple):
    """The cells of a payment. A payment due has no date if the invoice has no due date."""

    day: Text | None
    descriptions: list[Text]
    amount: Amount


class Names(NamedTuple):
    """The names of the fields of a table."""

    rows: str
    day: str
    description: str


PAYMENTS = Names("payments", "payment_date", "description")
DUES = Names("payments_due", "due_date", "status")


def find_rows(frame: Frame, lines: Sequence[Text]) -> list[Row]:
    """Puts the lines of each row together. A line that is not certain is left out."""
    rows: list[Row] = []
    for line in lines:
        row = _cut_row(frame, line)
        if row:
            rows.append(row)
        elif rows and _continues(frame, rows[-1], line):
            rows[-1].descriptions.append(line)
    return rows if rows and _has_clear_columns(frame, rows) else []


def read_rows(document: Document, names: Names, rows: Sequence[Row], currency: Currency) -> None:
    """Reads the rows of one table."""
    for row in rows:
        fields = document.data.add_row(names.rows)
        fields.read(names.day, row.day, convert=parse_short_date)
        fields.read(names.description, *row.descriptions)
        if currency.fits(row.amount.money):
            fields.read("amount", row.amount.text, convert=parse_amount)


def add_up(rows: Sequence[Row]) -> Decimal:
    """Returns the sum of the amounts."""
    return sum((row.amount.money.amount for row in rows), ZERO)


def _has_clear_columns(frame: Frame, rows: Sequence[Row]) -> bool:
    """Tells whether every description ends before the first amount starts."""
    end = max(part.right for row in rows for part in row.descriptions)
    start = min(row.amount.text.left for row in rows)
    return start - end >= NARROWEST_GAP * frame.unit


def _cut_row(frame: Frame, line: Text) -> Row | None:
    """Cuts the first line of a row, which has a description and an amount."""
    amount = cut_amount(frame, line, frame.place(END))
    if amount is None or not amount.before:
        return None
    *days, description = amount.before.cells
    if len(days) > 1 or not _is_description(frame, description):
        return None
    if not all(frame.is_text(day, LABELS) for day in days):
        return None
    return Row(next(iter(days), None), [description], amount)


def _is_description(frame: Frame, text: Text) -> bool:
    if contains_label(text) or has_unknown_label(text):
        return False
    return frame.is_text(text, DESCRIPTION_START)


def _continues(frame: Frame, row: Row, line: Text) -> bool:
    """Tells whether a line is the rest of a description."""
    before = row.descriptions[-1]
    return _is_description(frame, line) and frame.is_wrapped(before, line, DESCRIPTION_WIDTH)
