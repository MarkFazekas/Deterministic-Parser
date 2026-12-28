"""Recognises the lines that a browser adds at the edges of the printed pages."""

import re
from math import isclose
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# Such as "1/3", "1 of 3" and "Page 1 of 3".
PAGE_NUMBER = re.compile("(?:Page )?(?P<number>[0-9]+) ?(?:/|of) ?(?P<count>[0-9]+)")
# In points.
SAME_POINT = 1


class Edge(NamedTuple):
    """The first or the last line of each page."""

    lines: Sequence[Text]

    @property
    def is_numbered(self) -> bool:
        """Tells whether every page has its number here."""
        count = len(self.lines)
        numbered = enumerate(self.lines, start=1)
        return all(_has_page_number(line, number, count) for number, line in numbered)

    @property
    def is_repeated(self) -> bool:
        """Tells whether the same text is at the same place of every page."""
        first, *others = self.lines
        # On a single page, only a line with several parts can be told from the title and from data.
        if not others and len(first.cells) == 1:
            return False
        same = [line for line in self.lines if line.text == first.text]
        is_near = [isclose(line.top, first.top, abs_tol=SAME_POINT) for line in same]
        return len(same) == len(self.lines) and all(is_near)


def leave_out_browser_lines(pages: Sequence[Text]) -> Sequence[Text]:
    """Leaves out the header and the footer of a browser, so that they become leftovers and never data.

    They can be as large as the text of the invoice when that is printed smaller. What is certain is a page number on
    every page, or the same line on every page. On a single page, a page number at one edge vouches for the other one.
    """
    if not all(pages):
        return pages
    header = Edge([page.lines[0] for page in pages])
    footer = Edge([page.lines[-1] for page in pages])
    is_certain = len(pages) > 1 or header.is_numbered or footer.is_numbered
    added: list[Text] = []
    for edge in (header, footer):
        if edge.is_numbered or (is_certain and edge.is_repeated):
            added.extend(edge.lines)
    return [_leave_out(page, added) for page in pages]


def _leave_out(page: Text, added: Sequence[Text]) -> Text:
    return page.pick(line for line in page.lines if line not in added)


def _has_page_number(line: Text, number: int, count: int) -> bool:
    matches = [PAGE_NUMBER.fullmatch(cell.text) for cell in line.cells]
    numbers = [match.group("number", "count") for match in matches if match]
    return (str(number), str(count)) in numbers
