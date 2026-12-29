"""Knows the places of the layout, in points, and tells whether a text stands at one of them."""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text


SELLER_LEFT = 49.1
BUYER_LEFT = 316.6
# Between the two boxes.
BOX_GAP = 300
ITEM_LEFT = 46.05
FOOT_LEFT = 42.5
FOOT_RIGHT = 552.6
COPY_RIGHT = 553.1
PAYABLE_RIGHT = 550.85
WORDS_RIGHT = 548.85
PAGE_MIDDLE = 297.7

# The sizes tell the parts of the layout apart.
TITLE = 14.4
NAME = 9.82
WORDS = 8.5
ADDRESS = 9.16
USUAL = 7.85
DETAIL = 6.54
BOX_LABEL = 5.24
SAME_SIZE = 0.1

SAME_EDGE = 0.5
# A browser moves each line to a whole pixel, so a distance can be a pixel shorter or longer.
SAME_DISTANCE = 0.95
# The values stand up to 0.4 beside the middle of their header. A digit too many moves the middle by more than 2.
SAME_MIDDLE = 0.6
# In units of the font size. Columns are at least 0.8 apart, and the words of one text about 0.3.
COLUMN_GAP = 0.5


def follows(before: Text, after: Text, distance: float) -> bool:
    """Tells whether the second line stands below the first one at a distance, from top to top, on the same page."""
    is_near = abs(after.top - before.top - distance) <= SAME_DISTANCE
    return is_near and before.page == after.page


def is_text(text: Text, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size."""
    return text.is_single and abs(text.size - size) <= SAME_SIZE


def is_same(edge: float, other: float) -> bool:
    """Tells whether two edges are at the same place."""
    return abs(edge - other) <= SAME_EDGE


def starts_at(text: Text, left: float, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size with its left edge at a place."""
    return is_text(text, size) and is_same(text.left, left)


def ends_at(text: Text, right: float, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size with its right edge at a place."""
    return is_text(text, size) and is_same(text.right, right)


def find_middle(text: Text) -> float:
    """Returns the middle between the left and the right edge."""
    return (text.left + text.right) / 2


def is_centered(text: Text, middle: float) -> bool:
    """Tells whether a text stands around a place."""
    return abs(find_middle(text) - middle) <= SAME_MIDDLE


def split_cells(line: Text) -> Sequence[Text]:
    """Splits a line into the values of its columns, also if large numbers nearly touch each other.

    All columns are centred, so no edge is known at which `cut_before` could cut them.
    """
    words: list[Text] = []
    rest = line
    while rest:
        word = rest.search(r"\S+") or rest
        words.append(word)
        rest = rest.leave_out(word)
    cells = [words[:1]]
    for before, word in pairwise(words):
        if word.left - before.right > COLUMN_GAP * word.size:
            cells.append([])
        cells[-1].append(word)
    return [line.pick(cell) for cell in cells]


def are_below(cells: Sequence[Text], headers: Sequence[Text]) -> bool:
    """Tells whether each value stands in the middle below its header, and none is missing."""
    if len(cells) != len(headers):
        return False
    middles = map(find_middle, headers)
    are_centered = map(is_centered, cells, middles, strict=True)
    are_texts = map(is_text, cells)
    return all(are_centered) and all(are_texts)
