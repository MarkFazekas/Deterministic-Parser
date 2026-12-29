"""Tells whether lines are one text, by their distances and by the width at which the texts wrap."""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.design import Block
    from deterministic_parser.schemas.invoice.transaction_details.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.transaction_details.parts import Section

# The narrowest gap between two words, as a part of the font size.
WORD_GAP = 0.2


def is_block(frame: Frame, lines: Lines, form: Block | None = None) -> bool:
    """Tells whether these are the lines of one text. Without a form, it is a small text at the left edge."""
    form = form or frame.design.text
    left = frame.left + form.indent * frame.unit
    are_lines = frame.are_texts(lines, form.size, left)
    return are_lines and frame.are_connected(lines)


def is_between(frame: Frame, section: Section, form: Block | None = None) -> bool:
    """Tells whether the lines of a section are one text that fills the space between two headings."""
    heading, lines, below = section
    form = form or frame.design.text
    if not lines or not is_block(frame, lines, form):
        return False
    first, last = lines[0], lines[-1]
    is_near = frame.follows(heading, first, form.first)
    if heading.page != first.page:
        _, longest = form.first
        is_near = frame.goes_on(heading, first, longest)
    return is_near and frame.precedes(last, below, form.end)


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
