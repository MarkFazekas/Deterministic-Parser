"""Knows the edges of the content and the distances in it, which are the same in all receipts."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

# All lengths are in points at the usual scale, at which the title has the size 27.
TITLE_SIZE = 27
NAME_SIZE = 15
PAID_SIZE = 12
USUAL_SIZE = 10.5
SAME_SIZE = 0.2
TOLERANCE = 0.7
WIDTH = 610.5
# The columns with the number and the date, and with the totals, from the left edge.
DETAILS_LEFT = 157.75
TOTALS_LEFT = 394.5
# The table is a little narrower on both sides.
TABLE_INDENT = 0.75
# From the top of one line to the top of the next one of the same text, by its size.
LINE = 15
LINES = MappingProxyType({USUAL_SIZE: LINE, NAME_SIZE: 20.25})
# The edges of the paper, and the first line of a page below them.
PAGE_MARGIN = 36
PAGE_TOP = 39.12


@dataclass(frozen=True, slots=True)
class Frame:
    """The right edge of the content and its scale."""

    right: float
    unit: float

    @property
    def left(self) -> float:
        """The left edge of the content."""
        return self.right - WIDTH * self.unit

    @property
    def margins(self) -> tuple[float, float]:
        """The space above and below the content of a page."""
        margin = PAGE_MARGIN * self.unit
        return margin, margin

    def place(self, indent: float) -> float:
        """Returns the place at a distance from the left edge."""
        return self.left + indent * self.unit

    def is_near(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        difference = abs(edge - other)
        return difference <= TOLERANCE * self.unit

    def is_text(self, text: Text, size: float = USUAL_SIZE) -> bool:
        """Tells whether this is a single text of a size."""
        if not text or not text.is_single:
            return False
        difference = abs(text.size - size * self.unit)
        return difference <= SAME_SIZE * self.unit

    def is_below(self, before: Text, after: Text, distance: float) -> bool:
        """Tells whether a line stands at this distance below another one on the same page."""
        place = before.top + distance * self.unit
        return before.page == after.page and self.is_near(after.top, place)

    def is_first(self, before: Text, after: Text, lowest: float = 0) -> bool:
        """Tells whether a line is where the text of the next page starts, or up to a distance lower."""
        lower = after.top / self.unit - PAGE_TOP
        is_next = after.page == before.page + 1
        return is_next and -TOLERANCE <= lower <= lowest + TOLERANCE

    def take_run(self, before: Text, lines: Lines, distance: float, size: float = USUAL_SIZE) -> list[Text]:
        """Takes the lines of a text, the first of which stands at a distance below another line."""
        run: list[Text] = []
        above, step = before, distance
        for line in lines:
            is_next = self.is_below(above, line, step)
            if not is_next or not self.is_text(line, size):
                break
            run.append(line)
            above, step = line, LINES[size]
        return run
