"""Finds and reads the rows below the items. The last one is larger, and its label tells which of two forms it is.

Newer receipts end with the paid amount, and can have the total above it. Older ones end with the total, have more
space above the subtotal, and print the numbers of an item in the middle of its height. A receipt has to be of one form
in every place, so a label at the wrong place never fits.
"""

from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.amounts import CODE, find_currency, parse_code
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import (
    PAID_SIZE,
    TOLERANCE,
    TOTALS_LEFT,
    USUAL_SIZE,
)
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.labels import (
    AMOUNT_PAID,
    DISCOUNT,
    SUBTOTAL,
    TOTAL,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import Frame

    Labels = Sequence[Label]
    Amounts = dict[str, Decimal]

FIELDS = MappingProxyType({AMOUNT_PAID: "amount_paid", SUBTOTAL: "subtotal", DISCOUNT: "discount", TOTAL: "total"})
WITH_CODE = frozenset((TOTAL, AMOUNT_PAID))
# The rows that can stand directly above another one.
ABOVE = MappingProxyType(
    {
        DISCOUNT: (SUBTOTAL,),
        TOTAL: (SUBTOTAL, DISCOUNT),
        AMOUNT_PAID: (SUBTOTAL, DISCOUNT, TOTAL),
    }
)
# From the top of a row to the top of the next one, by the row below.
DISTANCES = MappingProxyType({DISCOUNT: 21, TOTAL: 25.5})
TO_LAST = 27.44
# A row can start this much lower at the top of a page, because of the space above it.
LOWEST_START = 15


class TotalRow(NamedTuple):
    """A row with its label, the code of the currency behind it and the amount. A missing part is empty."""

    label: Label
    wording: Text
    code: Text | None
    amount: Text
    # Whether it is large, as only the last row is.
    is_last: bool


class Totals(NamedTuple):
    """The rows from the subtotal to the last one."""

    rows: Sequence[TotalRow]
    # Whether the receipt is of the older form.
    is_old: bool

    @property
    def first_line(self) -> Text:
        """The label of the subtotal."""
        return self.rows[0].wording

    @property
    def last_line(self) -> Text:
        """The label of the last row."""
        return self.rows[-1].wording


def find_totals(frame: Frame, lines: Sequence[Text]) -> Totals:
    """Finds the rows in the lines that start with the subtotal."""
    first = _split_row(frame, lines[0], (SUBTOTAL,), USUAL_SIZE)
    rows = [first] if first else []
    for line in lines[1:]:
        row = _find_next(frame, rows, line)
        if row is None:
            break
        rows.append(row)
        if row.is_last:
            return Totals(rows, is_old=row.label is TOTAL)
    message = "The rows from the subtotal to the last total are not where they must be"
    raise SchemaError(message)


def read_totals(document: Document, totals: Totals) -> tuple[Currency | None, Amounts]:
    """Reads the rows whose amounts are in the currency of the last one, and returns the amounts by their fields."""
    last = totals.rows[-1]
    code = document.data.read("currency", last.code, convert=parse_code)
    currency = find_currency(code, last.amount.text)
    amounts: Amounts = {}
    if currency is None:
        return None, amounts
    for row in totals.rows:
        amounts |= _read_row(document, row, currency)
    return currency, amounts


def _read_row(document: Document, row: TotalRow, currency: Currency) -> Amounts:
    """Reads the amount of a row, and claims its label and the code that is the same as in the last row."""
    convert = currency.parse_discount if row.label is DISCOUNT else currency.parse
    name = FIELDS[row.label]
    amount = document.data.read(name, row.amount, convert=convert)
    if amount is None:
        return {}
    document.label(row.wording, row.label)
    if row.code and not row.is_last:
        document.fixed_text(row.code, f"({currency.code})")
    return {name: amount}


def _find_next(frame: Frame, rows: list[TotalRow], line: Text) -> TotalRow | None:
    """Finds the row below the others, which is the last one if it is large."""
    last = _split_row(frame, line, (AMOUNT_PAID, TOTAL), PAID_SIZE)
    row = last or _split_row(frame, line, (DISCOUNT, TOTAL), USUAL_SIZE)
    if not rows or row is None:
        return None
    return row if _follows(frame, rows[-1], row) else None


def _split_row(frame: Frame, line: Text, labels: Labels, size: float) -> TotalRow | None:
    """Splits a line with one of the labels. Only the two totals have the code of the currency."""
    label = next(filter(partial(_starts_with, line), labels), None)
    wording = line.find_words(label) if label else None
    if label is None or wording is None:
        return None
    rest = line.leave_out(wording)
    code = rest.search(CODE) if label in WITH_CODE else None
    amount = rest.leave_out(code) if code else rest
    row = TotalRow(label, wording, code, amount, is_last=size == PAID_SIZE)
    return row if _is_row(frame, line, row, size) else None


def _starts_with(line: Text, label: Label) -> bool:
    wording = line.find_words(label)
    return wording is not None and wording.left == line.left


def _is_row(frame: Frame, line: Text, row: TotalRow, size: float) -> bool:
    """Tells whether the parts of a row are at their places. The labels move to the left if an amount is long."""
    if row.label in WITH_CODE and row.code is None:
        return False
    parts = (line.leave_out(row.amount), row.amount)
    if not all(frame.is_text(part, size) for part in parts):
        return False
    is_at_left = line.left <= frame.place(TOTALS_LEFT + TOLERANCE)
    return is_at_left and frame.is_near(row.amount.right, frame.right)


def _follows(frame: Frame, before: TotalRow, row: TotalRow) -> bool:
    """Tells whether a row can stand below another one: at its distance, or at the top of the next page."""
    if before.label not in ABOVE[row.label]:
        return False
    above, below = before.wording, row.wording
    distance = TO_LAST if row.is_last else DISTANCES[row.label]
    is_below = frame.is_below(above, below, distance)
    is_next = is_below or frame.is_first(above, below, LOWEST_START)
    return is_next and frame.is_near(above.left, below.left)
