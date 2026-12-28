"""Reads the payment history of a receipt, a table with four columns."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.stripe.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.stripe.v0001.forms import read_name, read_number
from deterministic_parser.schemas.invoice.stripe.v0001.frame import SMALL
from deterministic_parser.schemas.invoice.stripe.v0001.labels import (
    AMOUNT_PAID,
    DATE_COLUMN,
    PAYMENT_HISTORY,
    PAYMENT_METHOD,
    RECEIPT_NUMBER,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame

COLUMNS = (PAYMENT_METHOD[1], DATE_COLUMN, AMOUNT_PAID, RECEIPT_NUMBER[1])
# In units of the usual font size, from the top of one line to the top of the next.
HEADING_TO_HEADER = 4.51
HEADER_TO_ROW = 2.29
ROW_DISTANCE = 3.67


class Receipt(NamedTuple):
    """What the rest of the receipt says about its payment, as it is printed. Its number can be missing."""

    day: str
    amount: str
    number: str

    def describes(self, line: Text) -> bool:
        """Tells whether a row is the payment of this receipt."""
        _, day, amount, number = (cell.text for cell in line.cells)
        if self.number and number != self.number:
            return False
        return (day, amount) == (self.day, self.amount)


class PaymentReader:
    """Reads the payment history."""

    def __init__(self, document: Document, frame: Frame, currency: Currency) -> None:
        """Takes the currency of the document."""
        self._document = document
        self._frame = frame
        self._currency = currency

    def read(self, lines: Sequence[Text], receipt: Receipt) -> None:
        """Reads the heading, the labels of the columns, and the rows that have a cell in each column."""
        heading, *others = lines
        if not others or not _is_header(self._frame, heading, others[0]):
            return
        header, *rows = others
        self._document.label(heading, PAYMENT_HISTORY)
        for cell, label in zip(header.cells, COLUMNS, strict=True):
            self._document.label(cell, label)
        payments = self._find_payments(header, rows)
        for payment in payments:
            _read_row(self._document, payment, self._currency)
        if not any(map(receipt.describes, payments)):
            message = "No row of the payment history has the date, the amount and the number of the receipt."
            self._document.warn("payment_differs", message, heading.page)

    def _find_payments(self, header: Text, rows: Sequence[Text]) -> list[Text]:
        """Finds the rows, up to one that is not at its place."""
        payments: list[Text] = []
        above = header
        distance = HEADER_TO_ROW
        for line in rows:
            is_near = self._frame.follows(above, line, distance)
            if not is_near or not _is_row(self._frame, header, line):
                break
            payments.append(line)
            above = line
            distance = ROW_DISTANCE
        return payments


def _is_header(frame: Frame, heading: Text, header: Text) -> bool:
    if not _has_columns(frame, header):
        return False
    pairs = zip(header.cells, COLUMNS, strict=True)
    known = [label.is_known(cell.text) for cell, label in pairs]
    are_known = all(known)
    is_near = frame.follows(heading, header, HEADING_TO_HEADER)
    return are_known and is_near and frame.has_size(header, SMALL)


def _is_row(frame: Frame, header: Text, line: Text) -> bool:
    """Tells whether a line has four cells that start or end where the labels of their columns do."""
    if not _has_columns(frame, line):
        return False
    *lefts, _ = [cell.left for cell in line.cells]
    *usual, _ = [cell.left for cell in header.cells]
    are_aligned = all(map(frame.is_same, lefts, usual, strict=True))
    return are_aligned and all(map(frame.is_single, line.cells))


def _has_columns(frame: Frame, line: Text) -> bool:
    has_all = len(line.cells) == len(COLUMNS)
    return has_all and frame.reaches_edges(line)


def _read_row(document: Document, line: Text, currency: Currency) -> None:
    method, day, amount, number = line.cells
    parsed = (
        read_name(method.text),
        parse_date(day.text),
        currency.parse_amount(amount.text),
        read_number(number.text),
    )
    if None in parsed:
        return
    row = document.data.add_row("payments")
    row.read("method", method)
    row.read("payment_date", day, convert=parse_date)
    row.read("amount", amount, convert=currency.parse_amount)
    row.read("receipt_number", number)
