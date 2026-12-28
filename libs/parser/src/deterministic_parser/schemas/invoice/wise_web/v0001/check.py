"""Recognises the invoices of the Wise web generator, in any language."""

from itertools import combinations
from math import isclose
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

COLUMN_COUNT = 3
# In units of the font size.
SAME_PLACE = 0.5
# As a part of the font size.
SAME_SIZE = 0.05


def check(first_page: Text) -> bool:
    """Looks for the grid of labels at the top."""
    return find_label_rows(first_page) is not None


def find_label_rows(first_page: Text) -> tuple[Text, Text] | None:
    """Finds the two rows with three labels each, which stand below each other in columns of the same width."""
    lines = [line for line in first_page.lines if len(line.cells) >= COLUMN_COUNT]
    rows = [line.pick(line.cells[:COLUMN_COUNT]) for line in lines]
    pairs = combinations(filter(_is_evenly_spaced, rows), 2)
    return next((pair for pair in pairs if _are_alike(*pair)), None)


def is_same_place(first: float, second: float, size: float) -> bool:
    """Tells whether two edges are at the same place, for text of a font size."""
    return isclose(first, second, abs_tol=SAME_PLACE * size)


def _is_evenly_spaced(row: Text) -> bool:
    first, second, third = (cell.left for cell in row.cells)
    return is_same_place(second - first, third - second, row.size)


def _are_alike(first: Text, second: Text) -> bool:
    if not isclose(first.size, second.size, rel_tol=SAME_SIZE):
        return False
    above = [cell.left for cell in first.cells]
    below = [cell.left for cell in second.cells]
    pairs = zip(above, below, strict=True)
    return all(is_same_place(*pair, first.size) for pair in pairs)
