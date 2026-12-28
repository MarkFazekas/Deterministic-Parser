"""Recognises the lines that a browser adds at the edges of the printed pages."""

import re
from math import isclose
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

# Such as "1/3", "1 of 3" and "Page 1 of 3".
PAGE_NUMBER = re.compile("(?:Page )?(?P<number>[0-9]+) ?(?:/|of) ?(?P<count>[0-9]+)")
# A header starts with the date and the time, in the language of the browser, and nothing else. Such as
# "27/12/2026, 10:15", "12/27/26, 9:15 PM" and "2026. 12. 27. 9:15"; a mark like "PM" or "p. m." has two letters.
DATE = r"[0-9]{1,4}([./-])\s?[0-9]{1,2}\1\s?[0-9]{1,4}\.?"
MARK = r"(?:\s?[^\W\d_]\.?\s?[^\W\d_]\.?)?"
TIME = rf"[0-9]{{1,2}}:[0-9]{{2}}(?::[0-9]{{2}})?{MARK}"
DATE_AND_TIME = re.compile(rf"{DATE},?{MARK}\s?{TIME}")
# In points.
SAME_POINT = 1
# The date and the title, or the address and the page number.
PART_COUNT = 2
# As a part of the font size.
SAME_SIZE = 0.01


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
        return _are_same(self.lines)


class BrowserLines(NamedTuple):
    """What a browser has added, where that is known; an edge without such lines is empty."""

    header: Sequence[Text]
    footer: Sequence[Text]

    def leave_out(self, page: Text) -> Text:
        """Returns the text of the document itself."""
        added = (*self.header, *self.footer)
        return page.pick(line for line in page.lines if line not in added)

    def claim(self, document: Document, *, left: float, right: float) -> None:
        """Claims what only a browser can have printed: it reaches into the side margins, where the layout has nothing.

        The margins are left and right of these two edges. A line that is less clear stays a leftover, such as one that
        lies at the edge of the text or over other text.
        """
        if _is_header(self.header, left):
            document.variable_text("browser_header", *self.header)
        if _is_footer(self.footer, left, right):
            document.variable_text("browser_footer", *self.footer)


def find_browser_lines(pages: Sequence[Text]) -> BrowserLines:
    """Finds the header and the footer of a browser, which must never become data.

    They can be as large as the text of the document when that is printed smaller. What is certain is a page number on
    every page, or the same line on every page. On a single page, a page number at one edge vouches for the other one.
    """
    if not all(pages):
        return BrowserLines((), ())
    header = Edge([page.lines[0] for page in pages])
    footer = Edge([page.lines[-1] for page in pages])
    is_certain = len(pages) > 1 or header.is_numbered or footer.is_numbered
    found = []
    for edge in (header, footer):
        is_added = edge.is_numbered or (is_certain and edge.is_repeated)
        found.append(edge.lines if is_added else ())
    return BrowserLines(*found)


def _is_header(lines: Sequence[Text], left: float) -> bool:
    dates = [line.cells[0] for line in lines]
    if not all(DATE_AND_TIME.fullmatch(date.text) for date in dates):
        return False
    return _are_same(lines) and _are_in_margin(lines, left)


def _is_footer(lines: Sequence[Text], left: float, right: float) -> bool:
    addresses = [line.cells[0] for line in lines]
    # An address has no space, so no other text can be hidden in it.
    if any(" " in address.text for address in addresses):
        return False
    is_at_the_end = all(line.right > right for line in lines)
    return is_at_the_end and _are_same(addresses) and _are_in_margin(lines, left)


def _are_in_margin(lines: Sequence[Text], left: float) -> bool:
    """Tells whether the lines start in the left margin and have two parts, so that no text of the document is there."""
    has_parts = all(map(_has_two_parts, lines))
    return has_parts and all(line.left < left for line in lines)


def _has_two_parts(line: Text) -> bool:
    sizes = [cell.size for cell in line.cells]
    return len(sizes) == PART_COUNT and isclose(*sizes, rel_tol=SAME_SIZE)


def _are_same(lines: Sequence[Text]) -> bool:
    if not lines:
        return True
    first = lines[0]
    same = [line for line in lines if line.text == first.text]
    is_near = [isclose(line.top, first.top, abs_tol=SAME_POINT) for line in same]
    return len(same) == len(lines) and all(is_near)


def _has_page_number(line: Text, number: int, count: int) -> bool:
    matches = [PAGE_NUMBER.fullmatch(cell.text) for cell in line.cells]
    numbers = [match.group("number", "count") for match in matches if match]
    return (str(number), str(count)) in numbers
