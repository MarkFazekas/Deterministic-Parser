"""Recognises the invoices by their places, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.nav_online.v0001.frame import BUYER_LEFT, LEFT
from deterministic_parser.schemas.invoice.nav_online.v0001.sheet import find_page_number

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

EDGES = (round(LEFT), round(BUYER_LEFT))


def check(first_page: Text) -> bool:
    """Looks for the page number at the bottom, and for the labels of the seller and the buyer side by side."""
    if find_page_number(first_page) is None:
        return False
    return any(map(_has_parties, first_page.lines))


def _has_parties(line: Text) -> bool:
    cells = line.cells
    edges = tuple(round(cell.left) for cell in cells)
    colons = [cell.search(":") for cell in cells]
    return edges == EDGES and all(colons)
