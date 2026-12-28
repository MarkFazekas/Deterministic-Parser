"""Knows the edges of the columns and the font sizes of the layout."""

from dataclasses import dataclass
from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.text_flow import TextFlow

# All lengths are in units of the usual font size.
SAME_EDGE = 0.15
# From the left edge of the first column to that of the second one.
MIDDLE = 18.27
SMALL = 0.95
USUAL = 1.05
LARGE = 1.5


@dataclass(frozen=True, slots=True)
class Frame:
    """The edges of the content of a page, the usual font size, and where the text of each page can go on."""

    left: float
    right: float
    unit: float
    flow: TextFlow

    @property
    def middle(self) -> float:
        """The left edge of the second column."""
        return self.left + MIDDLE * self.unit

    def is_same(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= SAME_EDGE * self.unit

    def is_small(self, text: Text) -> bool:
        """Tells whether a text has the size of a label or of the bank details."""
        return text.size < SMALL * self.unit

    def is_usual(self, text: Text) -> bool:
        """Tells whether a text has the usual size."""
        is_larger = text.size > USUAL * self.unit
        return not is_larger and not self.is_small(text)

    def is_large(self, text: Text) -> bool:
        """Tells whether a text has the size of the title, the name of the seller or the total."""
        return text.size >= LARGE * self.unit

    def take_aligned(self, lines: Iterable[Text], left: float) -> list[Text]:
        """Takes the lines that are one text and start at the left edge of a column."""
        single = [line for line in lines if line.is_single]
        return [line for line in single if self.is_same(line.left, left)]

    def measure(self, before: Text, after: Text) -> float:
        """Measures the distance of two lines; nothing is near a line on another page."""
        if before.page != after.page:
            return inf
        return (after.top - before.top) / self.unit

    def goes_on(self, before: Text, after: Text, distance: float) -> bool:
        """Tells whether a text can follow a line on the page before, if it is this far below it on the same page."""
        return self.flow.goes_on(before, after, distance * self.unit)
