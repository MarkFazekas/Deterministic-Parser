"""Recognises the invoices of elopage by the header of their table, in any language."""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# The number, the description and at least two of the other headers, some of which may have two lines.
SMALLEST_COUNT = 4
# From the left edge of the header "Description", in units of the font size of the headers: the middle of the first
# header, and the right edges of the headers for the quantity and for the VAT.
POSITION = -4.73
QUANTITY = 35.9
VAT = 51.03
TOLERANCE = 0.25


class Header(NamedTuple):
    """The middle line of the header, and the header of the descriptions."""

    line: Text
    description: Text


def check(first_page: Text) -> bool:
    """Looks for the header of the table."""
    return find_header(first_page) is not None


def find_header(page: Text) -> Header | None:
    """Finds the first line whose cells stand where the headers do."""
    for line in page.lines:
        cells = line.cells
        if len(cells) >= SMALLEST_COUNT and _is_header(*cells):
            return Header(line, cells[1])
    return None


def _is_header(position: Text, description: Text, *others: Text) -> bool:
    middle = (position.left + position.right) / 2
    if not _is_at(middle, description, POSITION):
        return False
    has_quantity = any(_is_at(cell.right, description, QUANTITY) for cell in others)
    has_vat = any(_is_at(cell.right, description, VAT) for cell in others)
    return has_quantity and has_vat


def _is_at(edge: float, description: Text, place: float) -> bool:
    distance = (edge - description.left) / description.size
    return abs(distance - place) <= TOLERANCE
