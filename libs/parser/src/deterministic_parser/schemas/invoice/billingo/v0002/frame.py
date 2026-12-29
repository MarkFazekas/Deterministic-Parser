"""Knows the places of the layout, and measures texts and distances in it.

All lengths are in points. The layout has one paper and one scale, and letters with or without serifs, which differ in
some sizes. The originals and the samples have the same distances up to about a point.
"""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

    type Lines = Sequence[Text]


class Design(NamedTuple):
    """The measures that depend on the letters."""

    # Of the title and of the number below it.
    title_size: float
    number_line: float
    address_size: float
    address_line: float
    # Of a number of the seller or the buyer.
    value_size: float


# In the order of the fields.
SANS = (15.6, 18, 9, 12, 8.4)
SERIF = (20.4, 21.8, 10.2, 13.8, 10.2)
DESIGNS = (Design(*SANS), Design(*SERIF))

TINY = 6
SMALL = 7.2
USUAL = 9
SAME_SIZE = 0.15
TITLE_LEFT = 36
LEFT = 38.4
SECOND_LEFT = 306.7
SAME_EDGE = 0.8
# From the top of one line to the top of the next.
SAME_DISTANCE = 1.1
LINE = 12
# The usual gap between two words, as a part of the font size.
WORD_GAP = 0.22
# How much a line that is broken inside a word can lack, as a part of the font size: a wide letter.
WIDE_LETTER = 0.9
FIRST_WORD = r"^\S+"
HYPHENATED_PART = r"^[^\s-]+-?"


def is_near(place: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two places are the same."""
    return abs(place - other) <= tolerance


def has_size(text: Text, size: float) -> bool:
    """Tells whether a text has a size of the layout."""
    return is_near(text.size, size, SAME_SIZE)


def is_text(text: Text, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size."""
    return bool(text) and text.is_single and has_size(text, size)


def is_text_from(text: Text, left: float, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size that starts at an edge."""
    return is_text(text, size) and is_near(text.left, left)


def is_text_to(text: Text, right: float, size: float = USUAL, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether this is a single text of a size that ends at an edge."""
    return is_text(text, size) and is_near(text.right, right, tolerance)


def follows(before: Text, after: Text, *distances: float, tolerance: float = SAME_DISTANCE) -> bool:
    """Tells whether a line stands at one of these distances below another one on the same page."""
    if before.page != after.page:
        return False
    distance = after.top - before.top
    return any(is_near(distance, usual, tolerance) for usual in distances)


def is_block(lines: Lines, distance: float) -> bool:
    """Tells whether each line follows the one before at a distance."""
    return all(follows(*pair, distance) for pair in pairwise(lines))


def is_full(line: Text, width: float) -> bool:
    """Tells whether a line has no space for another letter."""
    return _measure(line) > width - WIDE_LETTER * line.size


def goes_on(before: Text, after: Text, width: float) -> bool:
    """Tells whether a word was broken at the end of a line: where the line is full, or behind a hyphen of its own.

    Behind a hyphen, the next line starts with the part that had no space.
    """
    if is_full(before, width):
        return True
    part = after.search(HYPHENATED_PART)
    if part is None or not before.text.endswith("-"):
        return False
    return _measure(before) + _measure(part) > width


def is_wrapped(before: Text, after: Text, width: float) -> bool:
    """Tells whether a line had no space for the first word of the next one."""
    word = after.search(FIRST_WORD)
    if word is None:
        return False
    space = width - _measure(before) - _measure(word)
    return space < WORD_GAP * before.size


def are_different(labels: Iterable[Text]) -> bool:
    """Tells whether no two labels have the same wording, because the same wording cannot stand for two things."""
    wordings = [label.text for label in labels]
    return len(set(wordings)) == len(wordings)


def join(lines: Iterable[Text], gap: str = "") -> str:
    """Puts the texts of some lines together."""
    return gap.join(line.text for line in lines)


def _measure(text: Text) -> float:
    return text.right - text.left
