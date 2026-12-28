"""Tells whether a text goes on at the next page, which it does only if its own page is full."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple, Self

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping, Sequence

    from deterministic_parser.schema import Text

# In units of the font size.
# A browser never leaves the first or the last line of a text alone. So if two lines are left, they move to the next
# page together, and a full page can end one line early. The lines of all layouts are less than this apart.
KEPT_SPACE = 2
# Below a repeated header, a text starts up to 2.6 lower than the header ends.
LOWEST_START = 3
# Fonts state the top of their letters differently.
HIGHEST_START = -0.5


class Body(NamedTuple):
    """The part of a page that the text of the layout can fill, by its edges in points from the top of the page."""

    top: float
    bottom: float


class TextFlow:
    """Knows the body of each page, and tells whether a text of one page goes on at the next one.

    Ask it wherever lines of several pages are put into one text. Nothing else tells a stray text at the top of a page
    from the rest of the text on the page before.
    """

    def __init__(self, bodies: Mapping[int, Body]) -> None:
        """Takes the bodies by the numbers of their pages. A text never goes on from or to a page without one."""
        self._bodies = bodies

    @classmethod
    def between(
        cls,
        pages: Iterable[Text],
        margins: tuple[float, float],
        *,
        headers: Collection[Text] = (),
        footers: Collection[Text] = (),
    ) -> Self:
        """Measures the bodies from the edges of the paper, whatever its size is.

        The margins are the space above and below the body in points. The lines that are printed at the top or the end
        of some pages make it smaller if they reach into it, such as the repeated header of a table.
        """
        top, bottom = margins
        bodies = {}
        for page in pages:
            tops = [header.bottom for header in headers if header.page == page.page]
            bottoms = [footer.top for footer in footers if footer.page == page.page]
            start = max((top, *tops))
            end = min((page.page_height - bottom, *bottoms))
            bodies[page.page] = Body(start, end)
        return cls(bodies)

    def goes_on(self, before: Text, after: Text, distance: float) -> bool:
        """Tells whether a text at the top of the next page can follow the last line of a page.

        It can if it had no space on the page before. A text in the margin above the body of its page does not. The
        distance is the one between the two on the same page, from top to top in points.
        """
        return self._had_no_space(before, after, after.bottom, distance)

    def can_start(self, before: Text, block: Sequence[Text], distance: float) -> bool:
        """Tells whether a new text can start here: on the page of the line above it, or on the next one.

        On the next page it is told from a stray text only by its height. The layout keeps the block together, such as a
        label and the text below it, so all of it had no space on the page before.
        """
        first = block[0]
        if first.page == before.page:
            return True
        bottoms = [line.bottom for line in block if line.page == first.page]
        return self._had_no_space(before, first, max(bottoms), distance)

    def take_connected(self, lines: Sequence[Text], distance: float) -> list[Text]:
        """Takes the lines of a column until a page break at which its text does not go on."""
        run = list(lines[:1])
        for before, after in pairwise(lines):
            is_same_page = before.page == after.page
            if not is_same_page and not self.goes_on(before, after, distance):
                break
            run.append(after)
        return run

    def _had_no_space(self, before: Text, first: Text, bottom: float, distance: float) -> bool:
        """Tells whether what goes from the first line down to an edge had no space below a line of the page before."""
        body = self._bodies.get(before.page)
        next_body = self._bodies.get(first.page)
        is_next = first.page == before.page + 1
        if body is None or next_body is None or not is_next:
            return False
        # Where it would end if it stood on the page before.
        shift = before.top + distance - first.top
        end = bottom + shift + KEPT_SPACE * first.size
        start = (first.top - next_body.top) / first.size
        return end > body.bottom and HIGHEST_START <= start <= LOWEST_START
