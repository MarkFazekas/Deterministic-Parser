"""Separates what is printed on every page from the rest: the title and the numbers above, and the last line."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    LEFT,
    NEXT_LINE,
    RIGHT,
    follows,
    is_left,
    is_right,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# From the top of the last line to the end of the page.
HIGHEST_FOOTER = 26.5
LOWEST_FOOTER = 25
# Where the last line of the top stands, right above a thick line.
HIGHEST_TOP_END = 35
LOWEST_TOP_END = 36.2
PAGE_NUMBER = "[0-9]/[0-9]+$"


class Sheet(NamedTuple):
    """The parts of one page. What is not at its place is in none of them, or it is a part of the body."""

    top: Sequence[Text]
    body: Text
    # The name of the billing program.
    program: Text | None
    page_number: Text | None

    @property
    def footers(self) -> Sequence[Text]:
        """Both texts of the last line, as far as they are there."""
        return [text for text in (self.program, self.page_number) if text]


def find_sheet(page: Text) -> Sheet:
    """Finds the parts of a page."""
    top = _find_top(page)
    start = top[-1].bottom if top else 0
    page_number = find_page_number(page)
    if page_number is None:
        return Sheet(top, page.within(top=start), None, None)
    body = page.within(top=start, bottom=page_number.top)
    beside = page.within(top=page_number.top, right=page_number.left)
    program = beside if beside and is_left(beside, LEFT) else None
    return Sheet(top, body, program, page_number)


def find_page_number(page: Text) -> Text | None:
    """Finds a number such as "Page number: 1/2" at the right end of the last line."""
    last = page.cells[-1]
    if not is_right(last, RIGHT) or last.search(PAGE_NUMBER) is None:
        return None
    height = page.page_height - last.top
    return last if LOWEST_FOOTER <= height <= HIGHEST_FOOTER else None


def _find_top(page: Text) -> Sequence[Text]:
    """Finds the lines at the right edge, the last of which is always at the same height."""
    lines = list(page.lines[:1])
    for before, line in pairwise(page.lines):
        if not follows(before, line, NEXT_LINE):
            break
        lines.append(line)
    is_in_place = HIGHEST_TOP_END <= lines[-1].top <= LOWEST_TOP_END
    are_right = [is_right(each, RIGHT) for each in lines]
    return lines if is_in_place and all(are_right) else ()
