"""Tells whether lines are one text, by their distances and by the width at which the texts wrap."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import BELOW_HEADING, SMALL_SIZE

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Frame, Lines

# The narrowest gap between two words, as a part of the font size.
WORD_GAP = 0.2


def is_block(frame: Frame, lines: Lines) -> bool:
    """Tells whether these are the lines of one small text at the left edge."""
    are_lines = frame.are_texts(lines, SMALL_SIZE, frame.left)
    return are_lines and frame.are_connected(lines)


def is_between(frame: Frame, heading: Text, lines: Lines, below: Text | None) -> bool:
    """Tells whether the lines are one small text that fills the space between two headings."""
    if not lines or not is_block(frame, lines):
        return False
    first, last = lines[0], lines[-1]
    is_near = frame.follows(heading, first, BELOW_HEADING)
    if heading.page != first.page:
        _, longest = BELOW_HEADING
        is_near = frame.goes_on(heading, first, longest)
    return is_near and frame.precedes(last, below)


def is_full(frame: Frame, before: Text, after: Text, width: float) -> bool:
    """Tells whether a line had no space for the first word of the next one."""
    word = after.search(r"^\S+")
    gap = WORD_GAP * after.size
    return _has_no_space(before, word, width * frame.unit - gap)


def is_broken(frame: Frame, before: Text, after: Text, width: float) -> bool:
    """Tells whether a word without spaces goes on, because a line had no space for its next letter.

    A browser also breaks behind a hyphen. Then the next part as a whole had no space.
    """
    is_whole = before.text.endswith("-")
    start = after.search(r"^\S+" if is_whole else r"^\S")
    return _has_no_space(before, start, width * frame.unit)


def are_full(frame: Frame, lines: Lines, width: float) -> bool:
    """Tells whether a text takes another line only where the one before is full."""
    pairs = pairwise(lines)
    return all(is_full(frame, *pair, width) for pair in pairs)


def are_broken(frame: Frame, lines: Lines, width: float) -> bool:
    """Tells whether a word without spaces takes another line only where the one before is full."""
    pairs = pairwise(lines)
    return all(is_broken(frame, *pair, width) for pair in pairs)


def _has_no_space(line: Text, addition: Text | None, width: float) -> bool:
    if addition is None:
        return False
    needed = line.right - line.left
    needed += addition.right - addition.left
    return needed > width
