"""Reads the rows below the table: the total, and above it maybe the subtotal and the tax."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.thrivecart.v0001.amounts import LAST_AMOUNT
from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import INDENT
from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import SUBTOTAL, TAX, TOTAL
from deterministic_parser.schemas.money import parse_percentage

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.thrivecart.v0001.rows import Row

SIZE = 8.4
# The labels end here, or just before an amount that needs more space.
LABEL_END = 405.1
LABEL_GAP = 3.3
# From the top of one line to the top of the next.
LINE_TO_TOTALS = (27.9, 28.6)
NOTE_TO_TOTALS = (27, 27.9)
HEADER_TO_TOTALS = (27.9,)
ROW_DISTANCE = (23.3, 24)
# There is no tax without a subtotal.
WITH_TAX = 3
TAX_NAME = r"^[^()]+(?=\s\()"
RATE = r"(?<=\()[0-9]+(?:[.][0-9]+)?%(?=\):$)"
MARKS = (r"\((?=[^()]+\):$)", r"\):$")


class Total(NamedTuple):
    """The label and the amount of a row."""

    label: Text
    amount: Text


class _Reader:
    """Reads the rows, and keeps the amounts to check whether they add up."""

    def __init__(self, document: Document, currency: Currency) -> None:
        """Starts with nothing."""
        self.amounts: dict[str, Decimal] = {}
        self._document = document
        self._currency = currency

    def read(self, totals: Sequence[Total]) -> None:
        """Reads the total, and the subtotal and the tax above it. Nothing is read if there are other rows."""
        if len(totals) not in {1, WITH_TAX}:
            return
        *others, total = totals
        if others:
            subtotal, tax = others
            self._read_row("subtotal", SUBTOTAL, subtotal)
            self._read_tax(tax)
        self._read_row("total", TOTAL, total)

    def _read_row(self, name: str, label: Label, row: Total) -> None:
        if not self._document.label(row.label, label):
            return
        parse = self._currency.parse
        amount = self._document.data.read(name, row.amount, convert=parse)
        if amount is not None:
            self.amounts[name] = amount

    def _read_tax(self, row: Total) -> None:
        name, printed = map(row.label.search, (TAX_NAME, RATE))
        if name is None or printed is None:
            return
        rate = self._document.data.read("tax_rate", printed, convert=parse_percentage)
        if rate is not None:
            self.amounts["tax_rate"] = rate
        for mark in filter(None, map(row.label.search, MARKS)):
            self._document.fixed_text(mark, mark.text)
        self._read_row("tax", TAX, Total(name, row.amount))


def read_totals(document: Document, totals: Sequence[Total], currency: Currency) -> dict[str, Decimal]:
    """Reads the rows, and returns the amounts of those that are known."""
    reader = _Reader(document, currency)
    reader.read(totals)
    return reader.amounts


def find_totals(frame: Frame, header: Text, rows: Sequence[Row], lines: Lines) -> list[Total]:
    """Finds the rows, which end at the first line that is not in its place."""
    above = rows[-1].last_line if rows else header
    distances = _list_distances(rows)
    totals: list[Total] = []
    for line in lines:
        total = _split(frame, line)
        if total is None or not frame.follows(above, line, *distances):
            break
        totals.append(total)
        above = line
        distances = ROW_DISTANCE
    return totals


def _list_distances(rows: Sequence[Row]) -> tuple[float, ...]:
    if not rows:
        return HEADER_TO_TOTALS
    return NOTE_TO_TOTALS if rows[-1].notes else LINE_TO_TOTALS


def _split(frame: Frame, line: Text) -> Total | None:
    """Splits a row, whose label nearly touches a long amount."""
    amount = line.search(LAST_AMOUNT)
    if amount is None or not frame.ends_at(amount, INDENT):
        return None
    label = line.leave_out(amount)
    if not frame.are_texts((label, amount), SIZE):
        return None
    before_amount = amount.left - LABEL_GAP * frame.unit
    end = min(frame.place(LABEL_END), before_amount)
    return Total(label, amount) if frame.is_near(label.right, end) else None
