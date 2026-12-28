"""Knows the places of the two columns."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.text_flow import TextFlow

    # The texts of the two columns.
    Pair = tuple[Text | None, Text | None]

# All lengths are in units of the usual font size.
TOLERANCE = 0.1
# From the middle of the content to the second column.
SECOND_COLUMN = 0.14
# The lines of a column end this far before the next one.
COLUMN_END = 0.28
# Two columns never touch.
COLUMN_GAP = 0.07
# Where two columns are as near as two words, only the exact edge tells them apart.
CLEAR_GAP = 0.5
EXACT = 0.02
LARGE = 1.3
SAME_SIZE = 0.05


@dataclass(frozen=True, slots=True)
class Frame:
    """The edges of the content, its usual font size, and where the text of each page can go on."""

    left: float
    right: float
    unit: float
    flow: TextFlow

    @property
    def middle(self) -> float:
        """The middle of the content."""
        return (self.left + self.right) / 2

    @property
    def second(self) -> float:
        """The left edge of the second column."""
        return self.middle + SECOND_COLUMN * self.unit

    @property
    def first_end(self) -> float:
        """The edge at which the lines of the first column wrap."""
        return self.second - COLUMN_END * self.unit

    def is_same(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= TOLERANCE * self.unit

    def is_large(self, line: Text) -> bool:
        """Tells whether a text has the font size of the heading."""
        return line.size > LARGE * self.unit

    def is_usual(self, line: Text) -> bool:
        """Tells whether a text has the size of everything but the heading."""
        return abs(line.size - self.unit) <= SAME_SIZE * self.unit

    def is_centred(self, line: Text) -> bool:
        """Tells whether a line is a single text in the middle of the content."""
        middle = (line.left + line.right) / 2
        return line.is_single and self.is_same(middle, self.middle)

    def split(self, line: Text, edge: float) -> Pair:
        """Returns the text of each column, if it is a single one that starts at the left edge of the column.

        A text that crosses the edge is in no column.
        """
        first = line.within(right=edge)
        second = line.within(left=edge)
        if first and second and not self._are_apart(first, second, edge):
            return None, None
        end = edge - COLUMN_GAP * self.unit
        left = self._take(first, self.left, end)
        right = self._take(second, edge, self.right)
        return left, right

    def _are_apart(self, first: Text, second: Text, edge: float) -> bool:
        gap = second.left - first.right
        if gap >= CLEAR_GAP * self.unit:
            return True
        is_exact = abs(second.left - edge) <= EXACT * self.unit
        return is_exact and gap >= COLUMN_GAP * self.unit

    def _take(self, text: Text, left: float, right: float) -> Text | None:
        if not text.is_single or not self.is_usual(text):
            return None
        is_inside = text.right <= right + TOLERANCE * self.unit
        return text if is_inside and self.is_same(text.left, left) else None
