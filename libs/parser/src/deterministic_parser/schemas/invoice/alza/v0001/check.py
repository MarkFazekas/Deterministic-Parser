"""Recognises the layout by the places of its title and of the header of its table, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.alza.v0001.frame import LEFT, TITLES, is_near, is_text_from

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE_LEFT = 167.3
TITLE_BOTTOM = 45
TABLE_RIGHT = 579.3
# Some headers can be so near to each other that they are one cell.
HEADER_COUNTS = (7, 8, 9)


def check(first_page: Text) -> bool:
    """Looks for the title and the header of a table."""
    return find_title(first_page) is not None and find_header(first_page) is not None


def find_title(page: Text) -> Text | None:
    """Finds the title by its size and its place."""
    lines = page.within(bottom=TITLE_BOTTOM).lines
    titles = [line for line in lines if is_text_from(line, TITLE_LEFT, *TITLES)]
    return titles[0] if titles else None


def find_header(page: Text) -> Text | None:
    """Finds the line with the headers of the table."""
    return next(filter(is_header, page.lines), None)


def is_header(line: Text) -> bool:
    """Tells whether a line has the headers of the table."""
    is_wide = is_near(line.left, LEFT) and is_near(line.right, TABLE_RIGHT)
    has_digit = line.search("[0-9]") is not None
    return is_wide and not has_digit and len(line.cells) in HEADER_COUNTS
