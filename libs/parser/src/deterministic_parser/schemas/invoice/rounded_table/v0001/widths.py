"""Knows the widths of the columns, which say whether a text had to be broken.

Each column but the last two ends before the left edge of the next one. The last one ends at the right edge of the table,
so only the width of the last two together is known.
"""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import (
    TOLERANCE,
    WORD_GAP,
    are_wrapped,
    end_at,
    measure_width,
    start_at,
)
from deterministic_parser.schemas.invoice.rounded_table.v0001.table import NAMES

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.rounded_table.v0001.table import Row, Table

# Between the end of a column and the start of the next one.
PADDING = 16.5
# An amount is broken only once, behind its currency.
AMOUNT_LINES = 2


class _Range(NamedTuple):
    """The widths that a column can have: at least the first one, and at most the second one."""

    least: float
    most: float

    @property
    def is_possible(self) -> bool:
        """Tells whether there is such a width."""
        return self.least < self.most + TOLERANCE


class Widths:
    """The edges of the columns, and the breaks in them."""

    def __init__(self, table: Table) -> None:
        """Compares all amounts of the last two columns."""
        header = table.headers[0]
        self._lefts = [cell.left for cell in header.cells[:-1]]
        self._right = header.right
        tax, total = header.cells[-2:]
        taxes = _find_range(tax, table.rows, "tax")
        totals = _find_range(total, table.rows, "total")
        both = total.right - tax.left - PADDING
        # A column is broken only if the table has no space left, and then no other column is wider than it needs.
        is_narrow = taxes.most + totals.most >= both - TOLERANCE
        are_possible = taxes.is_possible and totals.is_possible
        self._are_last_explained = is_narrow and are_possible

    def explain(self, row: Row) -> bool:
        """Tells whether each text of a row stands at the edge of its column and is broken only where it had to be."""
        _, _, *amounts = map(row.list_parts, NAMES)
        price, tax, total = map(len, amounts)
        if max(tax, total) > 1 and not self._are_last_explained:
            return False
        if max(price, tax, total) > AMOUNT_LINES:
            return False
        return self._is_aligned(row) and all(self._list_explained(row))

    def _is_aligned(self, row: Row) -> bool:
        *others, last = map(row.list_parts, NAMES)
        are_left = map(start_at, others, self._lefts, strict=True)
        return all(are_left) and end_at(last, self._right)

    def _list_explained(self, row: Row) -> Iterator[bool]:
        """Tells for each column with a known width whether its lines were full."""
        for name, edges in zip(NAMES, pairwise(self._lefts), strict=False):
            left, end = edges
            width = end - left - PADDING
            yield are_wrapped(row.list_parts(name), width)


def _find_range(header: Text, rows: Iterable[Row], name: str) -> _Range:
    """Finds the widths with which the amounts of a column are broken as they are, in a table without space left."""
    column = [row.list_parts(name) for row in rows]
    parts = [part for lines in column for part in lines]
    least = max(map(measure_width, (header, *parts)))
    broken = [_measure_whole(parts) for parts in column if len(parts) > 1]
    return _Range(least, most=min(broken, default=least))


def _measure_whole(parts: Lines) -> float:
    """Measures how wide an amount would be on one line."""
    first = parts[0]
    gap = 0 if first.text.endswith("-") else WORD_GAP * first.size
    return sum(map(measure_width, parts)) + gap
