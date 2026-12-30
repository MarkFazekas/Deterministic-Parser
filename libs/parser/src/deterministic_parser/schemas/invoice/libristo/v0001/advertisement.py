"""Returns the texts beside the delivery address, with which the shop advertises itself."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.libristo.v0001.frame import TOTAL, is_text
from deterministic_parser.schemas.invoice.libristo.v0001.labels import STATUS, has_clear_label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims

MIDDLE = 490.9
SAME_MIDDLE = 1
# From the label of the delivery address to the first line.
START = 62.2
SAME_START = 1.5
# From the top of one line to the top of the next, in units of the size of the first one.
NEXT_LINE = 1.45


def read_advertisement(claims: Claims, page: Text, above: Text, end: float) -> None:
    """Reads the lines around the middle of their column: small ones, and then large ones."""
    first_top = above.top + START
    lines: list[Text] = []
    # Where the next line can start at the latest.
    lowest = first_top + SAME_START
    region = page.within(top=first_top - 1, bottom=end)
    for cell in filter(_is_centered, region.cells):
        if cell.top > lowest or has_clear_label(cell):
            continue
        lines.append(cell)
        lowest = cell.top + NEXT_LINE * cell.size
    claims.document.variable_text("advertisement", *lines)
    STATUS.warn_about_lines(claims.document, lines)


def _is_centered(cell: Text) -> bool:
    distance = (cell.left + cell.right) / 2 - MIDDLE
    is_known_size = is_text(cell) or is_text(cell, TOTAL)
    return is_known_size and abs(distance) <= SAME_MIDDLE
