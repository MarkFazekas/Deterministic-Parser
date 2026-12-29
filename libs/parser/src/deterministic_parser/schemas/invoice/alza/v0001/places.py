"""Tells where the next part below the totals must start.

The layout keeps a part together. If it has no space on the page, all of it moves to the top of the next one.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001.frame import is_near

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines

SAME_PLACE = 1.8
# The top of a part that has moved to the next page.
PAGE_TOP = 20
# A part that would end above this edge has space on its page.
PAGE_END = 788


class Place(NamedTuple):
    """The place of a line that is not read yet."""

    page: int
    top: float

    @classmethod
    def below(cls, line: Text, distance: float) -> Place:
        """Makes the place at a distance below a line."""
        return cls(line.page, line.top + distance)

    def moved(self, distance: float) -> Place:
        """Returns the place further down on the same page."""
        return Place(self.page, self.top + distance)

    def fits(self, part: Lines) -> bool:
        """Tells whether a part starts here, or at the top of the next page because it has no space here."""
        if not part:
            return False
        first, last = part[0], part[-1]
        if first.page == self.page:
            return is_near(first.top, self.top, SAME_PLACE)
        is_next = first.page == self.page + 1
        if not is_next or not is_near(first.top, PAGE_TOP, SAME_PLACE):
            return False
        height = last.bottom - first.top
        return self.top + height > PAGE_END
