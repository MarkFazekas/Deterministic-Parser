"""Recognises the layout by the places of its title and of the header of its table, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    LEFT,
    RIGHT,
    TITLE,
    ends_at,
    has_size,
    is_text,
    starts_at,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TABLE_RIGHT = 555.1
HEADER_COUNT = 7


def check(first_page: Text) -> bool:
    """Looks for a title that ends at the right edge above the header of a table."""
    header = find_header(first_page)
    if header is None:
        return False
    above = first_page.within(bottom=header.top)
    return any(is_title(line) for line in above.lines)


def is_title(line: Text) -> bool:
    """Tells whether a line is one of the title, by its size and its place."""
    return has_size(line, TITLE) and ends_at(line, RIGHT)


def find_header(page: Text) -> Text | None:
    """Finds the line with the headers of the table."""
    return next(filter(_is_header, page.lines), None)


def _is_header(line: Text) -> bool:
    if not (starts_at(line, LEFT) and ends_at(line, TABLE_RIGHT)):
        return False
    cells = line.cells
    return len(cells) == HEADER_COUNT and all(map(is_text, cells))
