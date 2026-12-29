"""Knows the places of the layout, and measures texts and distances in it.

All lengths are in points. The layout has one paper and one scale. The originals and the samples have the same distances
up to about a point.
"""

import re
from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

    type Lines = Sequence[Text]

TITLE = 20.66
HEADING = 14.35
DUE = 11.96
USUAL = 9.96
RATE_SIZE = 8.97
FOOTER = 7.97
TINY = 6.97
SAME_SIZE = 0.15
LEFT = 35.2
RIGHT = 562.4
SAME_EDGE = 0.8
# From the top of one line to the top of the next.
SAME_DISTANCE = 1.1
LINE = 12
# The usual gap between two words, as a part of the font size.
WORD_GAP = 0.22
# How much a line that is broken inside a word can lack, as a part of the font size: a wide letter.
WIDE_LETTER = 0.9
FIRST_WORD = r"^\S+"
HYPHEN_BREAK = re.compile(r"\S-$")


def is_near(place: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two places are the same."""
    return abs(place - other) <= tolerance


def has_size(text: Text, size: float) -> bool:
    """Tells whether a text has a size of the layout."""
    return is_near(text.size, size, SAME_SIZE)


def is_text(text: Text, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size."""
    return bool(text) and text.is_single and has_size(text, size)


def starts_at(text: Text, edge: float) -> bool:
    """Tells whether a text starts at an edge."""
    return bool(text) and is_near(text.left, edge)


def ends_at(text: Text, edge: float) -> bool:
    """Tells whether a text ends at an edge."""
    return bool(text) and is_near(text.right, edge)


def is_text_from(text: Text, left: float, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size that starts at an edge."""
    return starts_at(text, left) and is_text(text, size)


def is_text_to(text: Text, right: float, size: float = USUAL) -> bool:
    """Tells whether this is a single text of a size that ends at an edge."""
    return ends_at(text, right) and is_text(text, size)


def follows(before: Text, after: Text, *distances: float) -> bool:
    """Tells whether a line stands at one of these distances below another one on the same page."""
    if before.page != after.page:
        return False
    distance = after.top - before.top
    return any(is_near(distance, usual, SAME_DISTANCE) for usual in distances)


def take_block(lines: Lines, *distances: float) -> Lines:
    """Takes the lines from the first one on, as long as each follows the one before at one of these distances."""
    for place, pair in enumerate(pairwise(lines), start=1):
        if not follows(*pair, *distances):
            return lines[:place]
    return lines


def is_single_block(lines: Lines, edge: float, distances: Iterable[float]) -> bool:
    """Tells whether the lines are usual texts at an edge that follow each other at one of these distances."""
    are_texts = [is_text_from(line, edge) for line in lines]
    block = take_block(lines, *distances)
    return all(are_texts) and len(block) == len(lines)


def is_wrapped(before: Text, after: Text, width: float) -> bool:
    """Tells whether a line had no space for the first word of the next one."""
    word = after.search(FIRST_WORD)
    if word is None:
        return False
    space = width - _measure(before) - _measure(word)
    return space < WORD_GAP * before.size


def are_wrapped(lines: Iterable[Text], width: float) -> bool:
    """Tells whether each line goes on because it was full."""
    return all(is_wrapped(*pair, width) for pair in pairwise(lines))


def join_word(lines: Lines, width: float) -> str:
    """Puts a text together, with a space at each line end that is not inside a word.

    A word is broken behind a hyphen, or anywhere if it fills its line.
    """
    joined = ""
    for line in lines:
        joined += line.text
        is_full = _measure(line) > width - WIDE_LETTER * line.size
        is_broken = is_full and " " not in line.text
        joined += "" if is_broken or HYPHEN_BREAK.search(line.text) else " "
    return joined.strip()


def _measure(text: Text) -> float:
    return text.right - text.left
