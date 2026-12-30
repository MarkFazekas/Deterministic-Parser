"""Knows the places of the layout, in points, and tells whether a text stands at one of them."""

from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

LEFT = 55.4
RIGHT = 539.9
# The first line of a description and of a note starts with a space.
INDENTED = 57.4
# Where the longest line of a description ends.
NAME_RIGHT = 199

# The sizes tell the parts of the layout apart.
LARGE = 18
NAME = 12
FOOT = 10
USUAL = 8
SAME_SIZE = 0.1

SAME_EDGE = 0.5
# The program and a browser put the lines on two grids, whose distances differ by up to a pixel.
SAME_DISTANCE = 0.95


def is_text(text: Text, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size."""
    if not text or not text.is_single:
        return False
    return abs(text.size - size) <= SAME_SIZE


def starts_at(text: Text, left: float, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size with its left edge at a place."""
    distance = abs(text.left - left) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def ends_at(text: Text, right: float, size: float = USUAL) -> bool:
    """Tells whether this is one text of a size with its right edge at a place."""
    distance = abs(text.right - right) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def is_at_height(text: Text, top: float) -> bool:
    """Tells whether a text stands at a height of its page."""
    return abs(text.top - top) <= SAME_DISTANCE


def follows(before: Text, after: Text, distance: float) -> bool:
    """Tells whether the second line stands below the first one on the same page, at a distance from top to top."""
    top = before.top + distance
    return before.page == after.page and is_at_height(after, top)


def split_by_left(line: Text, lefts: Sequence[float]) -> Sequence[Text]:
    """Splits a line into the texts that start at some places, from left to right. One that is missing is empty."""
    parts = []
    rest = line
    for left in reversed(lefts):
        rest, part = rest.cut_before(left)
        parts.append(part)
    parts.reverse()
    for part, place in zip(parts, lefts, strict=True):
        if part and not starts_at(part, place):
            return ()
    return () if rest else parts


def split_by_right(line: Text, rights: Sequence[float]) -> Sequence[Text]:
    """Splits a line into the numbers that end at some places, or returns nothing if one is missing or elsewhere.

    Large numbers nearly touch each other, so the gaps alone do not tell the columns apart.
    """
    parts = []
    rest = line
    for right in rights:
        part, rest = rest.cut_after(right)
        parts.append(part)
    are_at_place = all(map(ends_at, parts, rights, strict=True))
    return parts if are_at_place and not rest else ()
