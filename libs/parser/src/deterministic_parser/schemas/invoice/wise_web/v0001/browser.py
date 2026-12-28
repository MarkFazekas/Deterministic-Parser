"""Recognises the lines that a browser adds at the edges of the printed pages."""

import re
from math import isclose
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# Such as "1/3", "1 of 3" and "Page 1 of 3".
PAGE_NUMBER = re.compile("(?:Page )?(?P<number>[0-9]+) ?(?:/|of) ?(?P<count>[0-9]+)")
# In points.
SAME_POINT = 1
FIRST_LINE = 0
LAST_LINE = -1


def leave_out_browser_lines(pages: Sequence[Text]) -> list[Text]:
    """Leaves out the header and the footer of a browser, so that they become leftovers and never data.

    They are the first and the last line of each page. A browser prints them in any size, so their size says nothing.
    What is certain is a page number on every page, or the same line at the same place of every page.
    """
    lines = [page.lines for page in pages]
    if not all(lines):
        return list(pages)
    first = [page_lines[FIRST_LINE] for page_lines in lines]
    last = [page_lines[LAST_LINE] for page_lines in lines]
    # With a page number at one edge, a single page is enough for the other edge.
    is_numbered = _have_page_numbers(first) or _have_page_numbers(last)
    added = [edge for edge in (first, last) if _is_added(edge, is_numbered=is_numbered)]
    return [_drop_lines(page, [edge[index] for edge in added]) for index, page in enumerate(pages)]


def _is_added(edge: Sequence[Text], *, is_numbered: bool) -> bool:
    if _have_page_numbers(edge):
        return True
    return (is_numbered or len(edge) > 1) and _are_repeated(edge)


def _have_page_numbers(edge: Sequence[Text]) -> bool:
    count = len(edge)
    return all(_has_page_number(line, number, count) for number, line in enumerate(edge, start=1))


def _has_page_number(line: Text, number: int, count: int) -> bool:
    matches = [PAGE_NUMBER.fullmatch(cell.text) for cell in line.cells]
    found = [(int(match["number"]), int(match["count"])) for match in matches if match]
    return (number, count) in found


def _are_repeated(edge: Sequence[Text]) -> bool:
    first = edge[0]
    return all(line.text == first.text and isclose(line.top, first.top, abs_tol=SAME_POINT) for line in edge)


def _drop_lines(page: Text, dropped: Sequence[Text]) -> Text:
    return page.pick(line for line in page.lines if line not in dropped)
