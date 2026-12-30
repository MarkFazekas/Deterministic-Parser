"""Finds the parts of a page: the line at its top, the header of the table and the lines below it."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.check import PAGE_NUMBER, find_copy
from deterministic_parser.schemas.invoice.netfone.v0001.frame import (
    HEAD,
    HEAD_BOTTOM,
    HEAD_LEFT,
    PAGE_MIDDLE,
    TITLE,
    find_middle,
    follows,
    is_centered,
    is_near,
    starts_at,
)
from deterministic_parser.schemas.invoice.netfone.v0001.grid import Grid, find_header

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

SYMBOL = r"\([^()\s]+\)$"
LINE = 9


class Header(NamedTuple):
    """The headers of the table with their columns, and the last of its one or two lines."""

    cells: Sequence[Text]
    grid: Grid
    top: Text
    last: Text


class Sheet(NamedTuple):
    """The parts of a page. The table is not there if a page has only the notes below the totals."""

    page: Text
    customer: Text | None
    title: Text | None
    copy: Text
    header: Header | None

    @property
    def has_right_number(self) -> bool:
        """Tells whether the printed page number is that of the page in the file."""
        return self.number == self.page.page

    @property
    def number(self) -> int:
        """The printed number of the page."""
        return self._numbers[0]

    @property
    def page_count(self) -> int:
        """The printed number of all pages."""
        return self._numbers[1]

    @property
    def above(self) -> Text:
        """What stands between the top line and the table."""
        end = self.header.top.top if self.header else HEAD_BOTTOM
        return self.page.within(top=HEAD_BOTTOM, bottom=end)

    @property
    def body(self) -> Sequence[Text]:
        """The lines below the header of the table, or below the top line."""
        start = self.header.last.bottom if self.header else HEAD_BOTTOM
        return self.page.within(top=start).lines

    @property
    def printed_number(self) -> str:
        """The number of the page and of all pages, such as "1/2"."""
        return (self.copy.search(PAGE_NUMBER) or self.copy).text

    @property
    def _numbers(self) -> Sequence[int]:
        return list(map(int, self.printed_number.split("/")))


def find_sheet(page: Text) -> Sheet | None:
    """Finds the parts of a page, unless it has no page number."""
    copy = find_copy(page)
    if copy is None:
        return None
    cells = page.within(bottom=HEAD_BOTTOM).cells
    customers = [cell for cell in cells if starts_at(cell, HEAD_LEFT, HEAD)]
    titles = [cell for cell in cells if is_centered(cell, PAGE_MIDDLE, TITLE)]
    header = _find_header(page)
    return Sheet(page, _take_only(customers), _take_only(titles), copy, header)


def _take_only(found: Sequence[Text]) -> Text | None:
    """Takes the text at a place, unless there are several, of which nothing tells the right one."""
    return found[0] if len(found) == 1 else None


def _find_header(page: Text) -> Header | None:
    lines = page.lines
    found = find_header(lines)
    if found is None:
        return None
    top, grid = found
    below = (line for line in lines if _is_second_line(top, line))
    last = next(below, top)
    cells = [_join_header(page, cell, last) for cell in top.cells]
    return Header(cells, grid, top, last)


def _is_second_line(top: Text, line: Text) -> bool:
    """Tells whether a line has only the symbols of the currency, which break off if a column is narrow."""
    if not follows(top, line, LINE):
        return False
    return all(_is_symbol_below(top, cell) for cell in line.cells)


def _is_symbol_below(top: Text, cell: Text) -> bool:
    is_symbol = cell.search(f"^{SYMBOL}") is not None
    return is_symbol and any(_is_below(header, cell) for header in top.cells)


def _join_header(page: Text, header: Text, last: Text) -> Text:
    """Adds the second line of a header, which is not there if the last line is that of the header itself."""
    has_second_line = last.top > header.bottom
    below = [cell for cell in last.cells if has_second_line and _is_below(header, cell)]
    return page.pick((header, *below))


def _is_below(header: Text, cell: Text) -> bool:
    return is_near(find_middle(header), find_middle(cell))
