"""Knows the places of the layout, and measures texts and distances in it.

All lengths are in points. The layout has one paper and one scale. The originals and the samples have the same places up
to about a point.
"""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

    type Lines = Sequence[Text]
    # The shortest and the longest one.
    type Distance = tuple[float, float]

TITLE = 19.3
SELLER = 13.15
TOTAL = 10.58
ISSUER = 9.7
BUYER = 8.87
USUAL = 7.91
TABLE = 7.02
FOOTER = 6.08
TINY = 5.1
SAME_SIZE = 0.08
SAME_EDGE = 0.8
# The usual gap between two words, as a part of the font size.
WORD_GAP = 0.23


def is_between(length: float, distance: Distance) -> bool:
    """Tells whether a length is neither shorter nor longer than a distance."""
    shortest, longest = distance
    return shortest <= length <= longest


def is_near(place: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two places are the same."""
    return abs(place - other) <= tolerance


def is_text(text: Text, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size."""
    return bool(text) and text.is_single and is_near(text.size, size, SAME_SIZE)


def is_text_from(text: Text, left: float, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size that starts at an edge."""
    return is_text(text, size) and is_near(text.left, left)


def is_text_to(text: Text, right: float, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size that ends at an edge."""
    return is_text(text, size) and is_near(text.right, right)


def follows(before: Text, after: Text, distance: Distance) -> bool:
    """Tells whether a line stands below another one on the same page, measured from top to top."""
    if before.page != after.page:
        return False
    return is_between(after.top - before.top, distance)


def are_even(lines: Lines, distance: Distance) -> bool:
    """Tells whether each line follows the one before."""
    return all(follows(*pair, distance) for pair in pairwise(lines))


def do_end_at(cells: Lines, ends: Sequence[float]) -> bool:
    """Tells whether these are the texts of a line of the tables, one at each right edge."""
    if len(cells) != len(ends):
        return False
    pairs = zip(cells, ends, strict=True)
    return all(is_text_to(cell, end, TABLE) for cell, end in pairs)


def take_block(lines: Lines, distance: Distance) -> Lines:
    """Takes the lines from the first one on, as long as each follows the one before."""
    for place, pair in enumerate(pairwise(lines), start=1):
        if not follows(*pair, distance):
            return lines[:place]
    return lines


def squash(lines: Iterable[str]) -> str:
    """Joins texts without any gap, because a line can break at a gap, at a hyphen or inside a long word."""
    return "".join("".join(lines).split())
