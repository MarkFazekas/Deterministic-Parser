"""Knows the columns in which the seller, the buyer and the place of delivery stand beside each other."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame

# In units of the usual font size. A line of one column ends at least this far before the next one.
COLUMN_GAP = 0.5


class Column(NamedTuple):
    """The lines of a column, and the places where it starts and where the next one starts."""

    lines: Sequence[Text]
    start: float
    end: float

    def contains(self, frame: Frame, line: Text, indent: float = 0) -> bool:
        """Tells whether a line starts at the edge of the column, or this far to the right of it, and ends in it."""
        start = self.start + frame.scale(indent)
        end = self.end - frame.scale(COLUMN_GAP)
        return frame.is_text_between(line, start, end)

    def is_block(self, frame: Frame) -> bool:
        """Tells whether the lines follow each other in the column."""
        are_inside = [self.contains(frame, line) for line in self.lines]
        return all(are_inside) and frame.is_block(self.lines, LINE)


def split_columns(frame: Frame, parties: Text, labels: Sequence[Text]) -> list[Column]:
    """Splits the lines into the seller and the columns below the labels."""
    starts = [label.left for label in labels]
    edges = [frame.left, *starts, frame.right + frame.unit]
    shift = frame.unit / 4
    columns: list[Column] = []
    for start, end in pairwise(edges):
        part = parties.within(left=start - shift, right=end - shift)
        # The first line of all columns but that of the seller is the label.
        lines = part.lines[1:] if columns else part.lines
        columns.append(Column(lines, start, end))
    return columns
