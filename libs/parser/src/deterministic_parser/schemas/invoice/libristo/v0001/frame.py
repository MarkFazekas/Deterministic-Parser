"""Knows the places of the layout, in points, and tells whether a text stands at one of them."""

from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Text

    type Cells = Iterable[Text]

LEFT = 44
# The right edge of the texts at the top right. A label without a value has a space behind it, which is not drawn.
RIGHT = 551.4

# The sizes tell the parts of the layout apart.
THANKS = 14.25
KIND = 12.75
TOTAL = 11.25
LARGE = 9
CONTACT = 7.5
USUAL = 6.75
RATE = 6
SMALL = 5.25
SAME_SIZE = 0.1

SAME_EDGE = 0.7
# The program puts its lines on a grid, whose distances differ by up to a pixel.
SAME_HEIGHT = 1.1

# Between two columns, in units of the font size.
COLUMN_GAP = 0.2

KIND_TOP = 46.4
THANKS_LEFT = 72
THANKS_TOP = 775.1


def is_text(text: Text | None, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size."""
    if not text or not text.is_single:
        return False
    return abs(text.size - size) <= SAME_SIZE


def starts_at(text: Text | None, left: float, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size with its left edge at a place."""
    distance = abs(text.left - left) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def ends_at(text: Text | None, right: float, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size with its right edge at a place."""
    distance = abs(text.right - right) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def is_between(distance: float, limits: tuple[float, float]) -> bool:
    """Tells whether a distance is one of those that the layout has."""
    shortest, longest = limits
    return shortest <= distance <= longest


def is_at_height(text: Text, top: float) -> bool:
    """Tells whether a text stands at a height of its page."""
    return abs(text.top - top) <= SAME_HEIGHT


def find_left(cells: Cells, left: float, top: float, size: float = USUAL) -> Text | None:
    """Finds the text of a size that starts at a place."""
    for cell in cells:
        if is_at_height(cell, top) and starts_at(cell, left, size):
            return cell
    return None


def find_right(cells: Cells, right: float, top: float, size: float = USUAL) -> Text | None:
    """Finds the text of a size that ends at a place."""
    for cell in cells:
        if is_at_height(cell, top) and ends_at(cell, right, size):
            return cell
    return None


def find_kind(page: Text) -> Text | None:
    """Finds the title, which says what the document is."""
    return find_right(page.cells, RIGHT, KIND_TOP, KIND)


def find_thanks(page: Text) -> Text | None:
    """Finds the large sentence at the bottom of each page."""
    return find_left(page.cells, THANKS_LEFT, THANKS_TOP, THANKS)


def split_at(line: Text, edge: float) -> tuple[Text, Text]:
    """Splits a line before a column that starts at an edge.

    The columns of the parties are only 0.3 of the font size apart, less than `cut_before` asks for. That is wider than
    the gap in a word, and the second part has to start exactly at the edge. Otherwise a text crosses it, and both parts
    are empty.
    """
    before = line.within(right=edge)
    after = line.within(left=edge)
    if after and abs(after.left - edge) > SAME_EDGE:
        return line.pick(()), line.pick(())
    if before and after:
        gap = after.left - before.right
        if gap < COLUMN_GAP * after.size:
            return line.pick(()), line.pick(())
    return before, after
