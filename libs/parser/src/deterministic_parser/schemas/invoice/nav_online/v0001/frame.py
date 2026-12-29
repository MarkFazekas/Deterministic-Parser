"""Knows the places of the layout, in points: its left and right edges, and the distances of its lines."""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    # The shortest and the longest distance from the top of a line to that of the next one.
    Step = tuple[float, float]

# The left edges. What is in a box or a table stands a little further to the right, and this tells the parts apart.
LEFT = 24
FIELD = 24.75
CELL = 25.5
BUYER_LEFT = 357.4
BUYER_FIELD = 358.13
# The right edges of the same.
RIGHT = 571.3
FIELD_RIGHT = 570.5
CELL_RIGHT = 569.77
SAME_EDGE = 0.3

# The lines of one text.
NEXT_LINE = (11.8, 12.2)
# The rows of the numbers of the seller, and those of the summary.
NEXT_ROW = (20, 21.2)
# From a heading of the summary to its first row, and from a VAT code to its meaning.
NEXT_IN_GROUP = (15.5, 16.7)


def follows(before: Text, after: Text, step: Step) -> bool:
    """Tells whether the second line stands below the first one at this distance, on the same page."""
    shortest, longest = step
    distance = after.top - before.top
    is_near = shortest <= distance <= longest
    return is_near and before.page == after.page


def is_row(cells: Sequence[Text], left: float, right: float) -> bool:
    """Tells whether these are two texts, one at the left edge and one at the right edge."""
    first, last = cells[0], cells[-1]
    is_in_place = is_left(first, left) and is_right(last, right)
    return is_in_place and tuple(cells) == (first, last)


def is_block(lines: Sequence[Text]) -> bool:
    """Tells whether the lines follow each other as those of one text."""
    are_near = [follows(*pair, NEXT_LINE) for pair in pairwise(lines)]
    return all(are_near)


def is_same(edge: float, other: float) -> bool:
    """Tells whether two edges are at the same place."""
    return abs(edge - other) <= SAME_EDGE


def is_left(text: Text, edge: float) -> bool:
    """Tells whether this is one text that starts at an edge."""
    return text.is_single and is_same(text.left, edge)


def is_right(text: Text, edge: float) -> bool:
    """Tells whether this is one text that ends at an edge."""
    return text.is_single and is_same(text.right, edge)


def find_middle(text: Text) -> float:
    """Returns the middle between the left and the right edge."""
    return (text.left + text.right) / 2


def find_height(lines: Sequence[Text]) -> float:
    """Returns the middle between the top of the first line and that of the last one."""
    return (lines[0].top + lines[-1].top) / 2
