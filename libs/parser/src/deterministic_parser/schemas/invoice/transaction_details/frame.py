"""Knows the edges and the scale of the page, and measures the distances in it."""

from dataclasses import dataclass
from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.design import SMALL_LINE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.design import Design, Range
    from deterministic_parser.schemas.text_flow import TextFlow

    Lines = Sequence[Text]

# All lengths are in points at the usual scale. This is the size of the texts in the tables.
USUAL_SIZE = 9
SAME_SIZE = 0.2
TOLERANCE = 1
SAME_LINE = 0.8


class Edges(NamedTuple):
    """The left and the right edge of something."""

    left: float
    right: float


@dataclass(frozen=True, slots=True)
class Frame:
    """The edges of the content, its scale and the bodies of the pages."""

    left: float
    right: float
    unit: float
    flow: TextFlow
    design: Design
    # The edges of the texts in the tables.
    table: Edges

    @property
    def width(self) -> float:
        """The width at the usual scale."""
        return (self.right - self.left) / self.unit

    def is_near(self, edge: float, other: float, tolerance: float = TOLERANCE) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= tolerance * self.unit

    def is_text(self, text: Text, size: float) -> bool:
        """Tells whether this is a single text of a size."""
        if not text or not text.is_single:
            return False
        return self.is_near(text.size, size * self.unit, SAME_SIZE)

    def are_texts(self, texts: Lines, size: float, left: float) -> bool:
        """Tells whether these are single texts of a size that start at an edge."""
        if not all(self.is_text(text, size) for text in texts):
            return False
        return all(self.is_near(text.left, left) for text in texts)

    def is_line(self, line: Text, size: float) -> bool:
        """Tells whether this is a single text of a size at the left edge of the page."""
        return self.are_texts([line], size, self.left)

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one line to the top of another one; nothing is near a line on another page."""
        if before.page != after.page:
            return inf
        return (after.top - before.top) / self.unit

    def follows(self, before: Text, after: Text, distances: Range) -> bool:
        """Tells whether a line stands at one of the usual distances below another one."""
        shortest, longest = distances
        return shortest <= self.measure(before, after) <= longest

    def precedes(self, last: Text, below: Text | None, distances: Range | None = None) -> bool:
        """Tells whether the next part stands where it must if nothing comes between, such as a stray text.

        Without distances, a heading is expected below a small text.
        """
        if below is None or below.page != last.page:
            return True
        return self.follows(last, below, distances or self.design.text.end)

    def goes_on(self, before: Text, after: Text, distance: float = SMALL_LINE) -> bool:
        """Tells whether a line belongs to the text of the one before it, also at the top of the next page."""
        if before.page != after.page:
            return self.flow.goes_on(before, after, distance * self.unit)
        return abs(self.measure(before, after) - distance) <= SAME_LINE

    def are_connected(self, lines: Lines, distance: float = SMALL_LINE) -> bool:
        """Tells whether each line goes on with the text of the one before it."""
        pairs = pairwise(lines)
        return all(self.goes_on(*pair, distance) for pair in pairs)
