"""Reads the payment history of a receipt, a table with four columns."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.stripe.v0001.dates import parse_date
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


def read_payments(document: Document, frame: Frame, lines: Sequence[Text], currency: Currency) -> None:
    """Reads the heading, the labels of the columns, and the rows that have a cell in each column."""
    heading, *others = lines
    if not others or not _is_header(frame, heading, others[0]):
        return
    header, *rows = others
    document.label(heading, PAYMENT_HISTORY)
    for cell, label in zip(header.cells, COLUMNS, strict=True):
        document.label(cell, label)
    above = header
    distance = HEADER_TO_ROW
    for line in rows:
        is_near = frame.follows(above, line, distance)
        if not is_near or not _is_row(frame, header, line):
            break
        above = line
        distance = ROW_DISTANCE
        _read_row(document, line, currency)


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
    has_amount = currency.parse_amount(amount.text) is not None
    if not has_amount or parse_date(day.text) is None:
        return
    row = document.data.add_row("payments")
    row.read("method", method)
    row.read("payment_date", day, convert=parse_date)
    row.read("amount", amount, convert=currency.parse_amount)
    row.read("receipt_number", number)
