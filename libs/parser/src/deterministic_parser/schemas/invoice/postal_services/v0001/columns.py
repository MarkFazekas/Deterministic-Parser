"""Finds the lines between the title and the items, which stand in two columns with values at a second edge."""

from itertools import pairwise, takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    CODE_LEFT,
    HEAD,
    HEAD_LINE,
    LEFT,
    RIGHT_COLUMN,
    SAME_DISTANCE,
    VALUE_LEFT,
    is_near,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

# The highest top of the dates and numbers. It is lower if the seller above them needs more space.
DETAILS_TOP = 327.7
# From the last line of the seller to the first of the dates.
BLOCK_GAP = 24


class Row(NamedTuple):
    """The texts of a line at the first and at the second edge of a column. One of them can be missing."""

    first: Text | None
    second: Text | None
    top: float


class Blocks(NamedTuple):
    """The rows of the seller, those of the dates and numbers below it, and those of the buyer at the right."""

    seller: Sequence[Row]
    details: Sequence[Row]
    buyer: Sequence[Row]

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels, because they end with a colon."""
        for row in (*self.seller, *self.details, *self.buyer):
            if row.first and row.first.text.endswith(":"):
                yield row.first


def find_blocks(region: Text) -> Blocks:
    """Finds the three blocks. One with a stray text or a gap in it is empty."""
    left, right = region.cut_before(RIGHT_COLUMN)
    rows = list(_list_rows(left, LEFT, VALUE_LEFT))
    seller = list(takewhile(lambda row: row.second is None, rows))
    details = rows[len(seller) :]
    return Blocks(
        seller=seller if follow_each_other(seller) else (),
        details=details if _starts_well(seller, details) and follow_each_other(details) else (),
        buyer=list(_list_rows(right, RIGHT_COLUMN, CODE_LEFT)),
    )


def _starts_well(seller: Sequence[Row], details: Sequence[Row]) -> bool:
    """Tells whether the dates stand where the seller above them says."""
    lowest = seller[-1].top + BLOCK_GAP if seller else 0
    top = max(DETAILS_TOP, lowest)
    return bool(details) and is_near(details[0].top, top, SAME_DISTANCE)


def follow_each_other(rows: Sequence[Row]) -> bool:
    """Tells whether each row is right below the one before."""
    tops = [row.top for row in rows]
    distances = (after - before for before, after in pairwise(tops))
    return all(is_near(distance, HEAD_LINE, SAME_DISTANCE) for distance in distances)


def _list_rows(column: Text, first_edge: float, second_edge: float) -> Iterator[Row]:
    """Lists the lines that have nothing but texts at the two edges."""
    for line in column.lines:
        first = _find_at(line, first_edge)
        second = _find_at(line, second_edge)
        found = [text for text in (first, second) if text]
        if len(found) == len(line.cells):
            yield Row(first, second, line.top)


def _find_at(line: Text, edge: float) -> Text | None:
    found = (cell for cell in line.cells if starts_at(cell, edge, HEAD))
    return next(found, None)
