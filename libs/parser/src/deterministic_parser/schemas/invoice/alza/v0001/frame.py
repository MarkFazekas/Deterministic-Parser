"""Knows the places of the layout, and measures texts and distances in it.

All lengths are in points. The layout has one paper and one scale. The originals and the samples have the same distances
up to about a point.
"""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    type Lines = Sequence[Text]
    # The smallest and the largest distance.
    type Span = tuple[float, float]

# The originals have two sizes of the title.
TITLES = (13.9, 12.9)
TITLE_OF_OFFERS = 11.9
WIDE = 9.9
SMALL = 9
USUAL = 8.9
SAME_SIZE = 0.06
LEFT = 15.9
SAME_EDGE = 0.8
SAME_MIDDLE = 1.5
# A pixel of the printing program, which places every line at a whole one.
SAME_DISTANCE = 0.8
# From the top of one line to the top of the next.
LINE = (10.5, 10.5)
# The usual gap between two words, as a part of the font size.
WORD_GAP = 0.27
FIRST_WORD = r"^\S+"


def is_near(place: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two places are the same."""
    return abs(place - other) <= tolerance


def is_text(text: Text, *sizes: float) -> bool:
    """Tells whether this is a single text of one of some sizes, or of the usual one."""
    if not (text and text.is_single):
        return False
    wanted = sizes or (USUAL,)
    return any(is_near(text.size, size, SAME_SIZE) for size in wanted)


def is_text_from(text: Text, left: float, *sizes: float) -> bool:
    """Tells whether this is such a text that starts at an edge."""
    return is_text(text, *sizes) and is_near(text.left, left)


def is_text_to(text: Text, right: float, *sizes: float) -> bool:
    """Tells whether this is such a text that ends at an edge."""
    return is_text(text, *sizes) and is_near(text.right, right)


def is_text_around(text: Text, middle: float, *sizes: float) -> bool:
    """Tells whether this is such a text with a certain middle."""
    own_middle = (text.left + text.right) / 2 if text else 0
    return is_text(text, *sizes) and is_near(own_middle, middle, SAME_MIDDLE)


def is_within(distance: float, span: Span) -> bool:
    """Tells whether a distance is one of the layout."""
    low, high = span
    return low - SAME_DISTANCE <= distance <= high + SAME_DISTANCE


def follows(before: Text, after: Text, *spans: Span) -> bool:
    """Tells whether a line stands at one of these distances below another one on the same page."""
    if before.page != after.page:
        return False
    distance = after.top - before.top
    return any(is_within(distance, span) for span in spans)


def are_texts_from(lines: Lines, left: float, *sizes: float) -> bool:
    """Tells whether all lines are such texts that start at an edge."""
    return all(is_text_from(line, left, *sizes) for line in lines)


def are_following(lines: Lines, *spans: Span) -> bool:
    """Tells whether each line stands at one of these distances below the one before it."""
    near = [follows(*pair, *spans) for pair in pairwise(lines)]
    return all(near)


def are_wrapped(lines: Lines, width: float) -> bool:
    """Tells whether each line had no space for the first word of the next one, so that all are one text."""
    wrapped = [is_wrapped(*pair, width) for pair in pairwise(lines)]
    return all(wrapped)


def is_wrapped(before: Text, after: Text, width: float) -> bool:
    """Tells whether a line had no space for the first word of the next one."""
    word = after.search(FIRST_WORD)
    if word is None:
        return False
    gap = WORD_GAP * before.size
    return measure(before) + gap + measure(word) > width


def measure(text: Text) -> float:
    """Measures the width of a line."""
    return text.right - text.left
