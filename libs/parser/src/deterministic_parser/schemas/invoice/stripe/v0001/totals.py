"""Finds the rows of the totals, which always come in the same order."""

import re
from math import isclose
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.stripe.v0001.amounts import MONEY, find_document_currency
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE, USUAL
from deterministic_parser.schemas.invoice.stripe.v0001.labels import (
    REVERSE_CHARGE,
    SUBTOTAL,
    TOTAL,
    TOTAL_WITHOUT_TAX,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.stripe.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.stripe.v0001.labels import Kind

# In units of the usual font size.
TOTALS_START = 30.67
# From the last line of the items or from the header of the table.
ITEMS_TO_TOTALS = (3.25, 3.67)
HEADER_TO_TOTALS = (1.96, 2.37)
# The documents have narrow or wide rows.
ROW_DISTANCES = (1.58, 2.42)
SAME_ROW_DISTANCE = 0.05
LAST_AMOUNT = rf"(?<!\S){MONEY}(?: [A-Z]{{3}})?$"
# Between a label and the amount.
LABEL_GAP = 1.3
# Such as `VAT (8.25% on $271.62)`, `WELCOME ($12.00 off)` and `WELCOME (20% off)`.
TAX_LABEL = re.compile(r"\S\s[(][^()]+%\son\s[^()]+[)]$")
DISCOUNT_LABEL = re.compile(r"\S\s[(][^()]+\soff[)]$")

LAST_ROW = "last"
DISCOUNT_ROW = "discounts"
TAX_ROW = "taxes"
NOTE_ROW = "tax_notes"
PLAIN_ROWS = (("subtotal", SUBTOTAL), ("total_excluding_tax", TOTAL_WITHOUT_TAX), ("total", TOTAL))
# The order of the rows. Those with the same place can be mixed and repeated.
ORDER: Mapping[str, int] = MappingProxyType(
    {
        "subtotal": 0,
        DISCOUNT_ROW: 1,
        "total_excluding_tax": 2,
        TAX_ROW: 3,
        NOTE_ROW: 3,
        "total": 4,
        LAST_ROW: 5,
    }
)
REQUIRED_ROWS = frozenset(("subtotal", "total", LAST_ROW))
REPEATED_ROWS = frozenset((DISCOUNT_ROW, TAX_ROW, NOTE_ROW))


class TotalRow(NamedTuple):
    """The lines of a label, and the amount beside the first one, which only a sentence about the tax does not have."""

    lines: list[Text]
    amount: Text | None
    # Empty if the label is not known.
    name: str = ""

    @property
    def wording(self) -> str:
        """The label."""
        return "\n".join(line.text for line in self.lines)


class Totals(NamedTuple):
    """The rows, the number of their lines, and the currency."""

    rows: Sequence[TotalRow]
    line_count: int
    currency: Currency

    @property
    def amount_count(self) -> int:
        """The number of rows with an amount."""
        return sum(row.amount is not None for row in self.rows)

    @property
    def last_line(self) -> Text:
        """The line at the bottom."""
        return self.rows[-1].lines[-1]

    @property
    def last_amount(self) -> str:
        """The amount that is due or paid, as it is printed."""
        amount = self.rows[-1].amount
        return amount.text if amount else ""


def find_first_total(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the subtotal, whose label is where no text of the table is."""
    for place, line in enumerate(lines):
        row = _split_row(frame, line)
        if row and row.amount and SUBTOTAL.is_known(row.wording):
            return place
    message = "The subtotal is missing"
    raise SchemaError(message)


def find_totals(frame: Frame, lines: Sequence[Text], kind: Kind) -> Totals:
    """Finds the rows, which start in the first line."""
    rows = _RowFinder(frame, kind).find(lines)
    last = rows[-1]
    currency = find_document_currency(last.amount.text) if last.amount else None
    names = [row.name for row in rows if row.name]
    if currency is None or not _are_complete(names):
        message = "The totals are not as expected"
        raise SchemaError(message)
    line_count = sum(len(row.lines) for row in rows)
    return Totals(rows, line_count, currency)


class _RowFinder:
    """Puts the lines of each row together, up to the last row."""

    def __init__(self, frame: Frame, kind: Kind) -> None:
        self._frame = frame
        self._kind = kind
        self._rows: list[TotalRow] = []
        # All rows of a document have the same distance.
        self._distances: Sequence[float] = ROW_DISTANCES

    def find(self, lines: Sequence[Text]) -> list[TotalRow]:
        for line in lines:
            row = _split_row(self._frame, line)
            is_over = LAST_ROW in {added.name for added in self._rows}
            if row is None or is_over or line.page != lines[0].page:
                break
            if not self._add(row):
                break
        return self._rows

    def _add(self, row: TotalRow) -> bool:
        """Adds a row, or a line to the label of the row above it, and tells whether that is certain."""
        if row.amount or row.wording == REVERSE_CHARGE:
            if self._rows and not self._is_next(row):
                return False
            self._rows.append(self._name(row))
            return True
        if not self._rows:
            return False
        before = self._rows[-1]
        line = row.lines[0]
        if not _continues(self._frame, before, line):
            return False
        longer = TotalRow([*before.lines, line], before.amount)
        self._rows[-1] = self._name(longer)
        return True

    def _is_next(self, row: TotalRow) -> bool:
        above = self._rows[-1].lines[-1]
        distance = self._frame.measure(above, row.lines[0])
        near = [usual for usual in self._distances if isclose(distance, usual, abs_tol=SAME_ROW_DISTANCE)]
        self._distances = near
        return bool(near)

    def _name(self, row: TotalRow) -> TotalRow:
        return row._replace(name=_find_name(row, self._kind))


def _are_complete(names: Sequence[str]) -> bool:
    """Tells whether the rows that every document has are there, all in their order and none of them twice."""
    places = [ORDER[name] for name in names]
    single = [name for name in names if name not in REPEATED_ROWS]
    is_ordered = places == sorted(places)
    is_repeated = len(single) > len(set(single))
    missing = REQUIRED_ROWS.difference(names)
    return is_ordered and not is_repeated and not missing


def _split_row(frame: Frame, line: Text) -> TotalRow | None:
    """Splits a line into a label and an amount, or returns nothing if one of them is not at its place."""
    is_at_the_end = frame.is_same(line.right, frame.right)
    amount = line.search(LAST_AMOUNT) if is_at_the_end else None
    label = line.within(right=amount.left) if amount else line
    is_clear = amount is None or frame.has_size(amount, USUAL)
    if not label or not is_clear:
        return None
    is_label = frame.is_text(label, USUAL, TOTALS_START)
    return TotalRow([label], amount) if is_label else None


def _continues(frame: Frame, row: TotalRow, line: Text) -> bool:
    """Tells whether a line continues the label above it, which had no space for the next word."""
    before = row.lines[-1]
    if row.amount is None or not frame.follows(before, line, LINE):
        return False
    limit = row.amount.left - LABEL_GAP * frame.unit
    return frame.is_wrapped(before, line, limit)


def _find_name(row: TotalRow, kind: Kind) -> str:
    """Finds what a row is, by its whole label. An unknown label has no name."""
    if row.amount is None:
        return NOTE_ROW
    wording = row.wording
    _, last = kind.amount
    for name, label in (*PLAIN_ROWS, (LAST_ROW, last)):
        if label.is_known(wording):
            return name
    if TAX_LABEL.search(wording):
        return TAX_ROW
    return DISCOUNT_ROW if DISCOUNT_LABEL.search(wording) else ""
