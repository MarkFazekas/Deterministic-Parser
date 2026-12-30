"""Recognises the documents by the columns of their table and the page number, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.netfone.v0001.frame import HEAD, HEAD_BOTTOM, HEAD_RIGHT, ends_at
from deterministic_parser.schemas.invoice.netfone.v0001.grid import find_header

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

PAGE_NUMBER = "[0-9]+/[0-9]+"


def check(first_page: Text) -> bool:
    """Looks for the page number in the corner, and then for the headers of the table."""
    return find_copy(first_page) is not None and find_header(first_page.lines) is not None


def find_copy(page: Text) -> Text | None:
    """Finds the text in the right corner of a page, which has the numbers of the page and of all pages."""
    cells = page.within(bottom=HEAD_BOTTOM).cells
    in_corner = (cell for cell in cells if ends_at(cell, HEAD_RIGHT, HEAD))
    return next((cell for cell in in_corner if cell.search(PAGE_NUMBER)), None)
