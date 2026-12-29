"""Recognises the layout by the places of its title and of the header of its table, whatever their wordings are."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billzone.v0001.places import TABLE, TITLE, is_near, is_text

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE_LEFT = 25.45
TITLE_TOP = 46.9
TITLE_TOLERANCE = 0.2
TABLE_LEFT = 21.7
TABLE_RIGHT = 573.3
HEADER_COUNT = 8


def check(first_page: Text) -> bool:
    """Looks for the title at the top and the header of the table."""
    has_header = any(map(is_item_header, first_page.lines))
    return has_header and find_title(first_page) is not None


def find_title(page: Text) -> Text | None:
    """Finds the title by its size and its place."""
    return next(filter(_is_title, page.cells), None)


def is_item_header(line: Text) -> bool:
    """Tells whether a line has the names of all columns of the table."""
    cells = line.cells
    if len(cells) != HEADER_COUNT:
        return False
    is_wide = is_near(line.left, TABLE_LEFT) and is_near(line.right, TABLE_RIGHT)
    return is_wide and all(is_text(cell, TABLE) for cell in cells)


def _is_title(cell: Text) -> bool:
    is_large = is_near(cell.size, TITLE, TITLE_TOLERANCE)
    return is_large and is_near(cell.left, TITLE_LEFT) and is_near(cell.top, TITLE_TOP)
