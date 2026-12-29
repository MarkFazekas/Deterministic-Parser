"""Recognises the layout by the places and sizes of its title and of the headings of the seller and the buyer."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.geometry import is_text_from
from deterministic_parser.schemas.invoice.billingo.v0001.frame import LEFT, SECOND_LEFT, SMALL, TITLE_LEFT

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# The larger one is that of an invoice on paper.
TITLE_SIZES = (18.6, 27.6)
HEADING_COUNT = 2


def check(first_page: Text) -> bool:
    """Looks for a title above the two headings, in any language."""
    headings = find_headings(first_page)
    if headings is None:
        return False
    above = first_page.within(bottom=headings.top)
    return any(map(is_title, above.lines))


def is_title(line: Text) -> bool:
    """Tells whether a line is the title."""
    return any(is_text_from(line, TITLE_LEFT, size) for size in TITLE_SIZES)


def find_headings(page: Text) -> Text | None:
    """Finds the line with the headings of the seller and the buyer."""
    return next(filter(_are_headings, page.lines), None)


def _are_headings(line: Text) -> bool:
    cells = line.cells
    if len(cells) != HEADING_COUNT:
        return False
    seller, buyer = cells
    return is_text_from(seller, LEFT, SMALL) and is_text_from(buyer, SECOND_LEFT, SMALL)
