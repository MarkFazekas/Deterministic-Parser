"""Knows the edges of the columns and the font sizes of the layout."""

from dataclasses import dataclass
from math import inf
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.wise_classic.v0001.words import COLUMN_GAP, is_single

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Text

# All lengths are in units of the usual font size.
SAME_EDGE = 0.15
# Where a line is cut, beside the edge at which a column is aligned.
CUT = 0.2
# From the left edge of the first column to that of the second one.
MIDDLE = 18.27
SMALL = 0.95
USUAL = 1.05
LARGE = 1.5


@dataclass(frozen=True, slots=True)
class Frame:
    """The edges of the content of a page, and the usual font size."""

    left: float
    right: float
    unit: float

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

    def cut_before(self, line: Text, edge: float) -> tuple[Text, Text]:
        """Cuts a line before the left edge of a column. Both parts are empty if a text crosses the edge."""
        return self._cut(line, edge - CUT * self.unit)

    def cut_after(self, line: Text, edge: float) -> tuple[Text, Text]:
        """Cuts a line after the right edge of a column. Both parts are empty if a text crosses the edge."""
        return self._cut(line, edge + CUT * self.unit)

    def take_aligned(self, lines: Iterable[Text], left: float) -> list[Text]:
        """Takes the lines that are one text and start at the left edge of a column."""
        filled = filter(None, lines)
        aligned = [line for line in filled if self.is_same(line.left, left)]
        return list(filter(is_single, aligned))

    def measure(self, before: Text, after: Text) -> float:
        """Measures the distance of two lines; nothing is near a line on another page."""
        if before.page != after.page:
            return inf
        return (after.top - before.top) / self.unit

    def _cut(self, line: Text, edge: float) -> tuple[Text, Text]:
        before = line.within(right=edge)
        after = line.within(left=edge)
        if before and after:
            gap = after.left - before.right
            if gap < COLUMN_GAP * self.unit:
                nothing = line.pick(())
                return nothing, nothing
        return before, after
