"""Knows the edges and the scale of the page, and measures the distances in it."""

from dataclasses import dataclass
from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.text_flow import TextFlow

    Lines = Sequence[Text]
    # The smallest and the largest distance, from the top of one line to that of another one.
    Range = tuple[float, float]

# All lengths are in points at the usual scale, at which the labels of the fields have the size 7.
SMALL_SIZE = 7
USUAL_SIZE = 9
HEADING_SIZE = 12
TITLE_SIZE = 14
SAME_SIZE = 0.2
TOLERANCE = 1
SMALL_LINE = 12
SAME_LINE = 0.8
# From a heading to the first line of a small text, and from its last line to the next heading.
BELOW_HEADING = (22, 25.5)
ABOVE_HEADING = (14, 18)


@dataclass(frozen=True, slots=True)
class Frame:
    """The edges of the content, its scale and the bodies of the pages."""

    left: float
    right: float
    unit: float
    flow: TextFlow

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

    def precedes(self, last: Text, below: Text | None, distances: Range = ABOVE_HEADING) -> bool:
        """Tells whether the next part stands where it must if nothing comes between, such as a stray text."""
        if below is None or below.page != last.page:
            return True
        return self.follows(last, below, distances)

    def goes_on(self, before: Text, after: Text, distance: float = SMALL_LINE) -> bool:
        """Tells whether a line belongs to the text of the one before it, also at the top of the next page."""
        if before.page != after.page:
            return self.flow.goes_on(before, after, distance * self.unit)
        return abs(self.measure(before, after) - distance) <= SAME_LINE

    def are_connected(self, lines: Lines, distance: float = SMALL_LINE) -> bool:
        """Tells whether each line goes on with the text of the one before it."""
        pairs = pairwise(lines)
        return all(self.goes_on(*pair, distance) for pair in pairs)
