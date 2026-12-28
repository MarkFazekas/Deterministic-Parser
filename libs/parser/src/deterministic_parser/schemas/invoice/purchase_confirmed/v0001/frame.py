"""Knows the edges of the content and measures the distances in it."""

from dataclasses import dataclass
from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

# All lengths are in points at the usual scale, at which the title has the size 21. A browser can print any scale.
TITLE_SIZE = 21
TOTAL_SIZE = 18
USUAL_SIZE = 12
SMALL_SIZE = 10.5
SAME_SIZE = 0.2
TOLERANCE = 1


@dataclass(frozen=True, slots=True)
class Frame:
    """The edges of the content and its scale."""

    left: float
    right: float
    unit: float

    @property
    def width(self) -> float:
        """The width at the usual scale."""
        return (self.right - self.left) / self.unit

    def place(self, part: float) -> float:
        """Returns the place at a part of the width."""
        return self.left + part * (self.right - self.left)

    def is_near(self, edge: float, other: float, tolerance: float = TOLERANCE) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= tolerance * self.unit

    def is_text(self, text: Text, size: float) -> bool:
        """Tells whether this is a single text of a size."""
        return bool(text) and text.is_single and self.has_size(text, size)

    def has_size(self, text: Text, size: float) -> bool:
        """Tells whether the largest letters have this size."""
        return self.is_near(text.size, size * self.unit, SAME_SIZE)

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one line to the top of another one on the same page."""
        return (after.top - before.top) / self.unit

    def follows(self, before: Text, after: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one."""
        if before.page != after.page:
            return False
        measured = self.measure(before, after)
        differences = [abs(measured - distance) for distance in distances]
        return min(differences) <= TOLERANCE

    def are_columns(self, size: float, distance: float, *columns: Lines) -> bool:
        """Tells whether each column has only texts of this size, which follow each other at this distance."""
        texts = [line for lines in columns for line in lines]
        pairs = [pair for lines in columns for pair in pairwise(lines)]
        if not all(self.is_text(text, size) for text in texts):
            return False
        return all(self.follows(*pair, distance) for pair in pairs)

    def start_at(self, lines: Lines, edge: float) -> bool:
        """Tells whether all lines start at an edge."""
        return all(self.is_near(line.left, edge) for line in lines)

    def end_at(self, lines: Lines, edge: float) -> bool:
        """Tells whether all lines end at an edge."""
        return all(self.is_near(line.right, edge) for line in lines)
