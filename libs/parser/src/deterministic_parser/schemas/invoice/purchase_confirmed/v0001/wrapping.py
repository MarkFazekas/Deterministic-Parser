"""Tells whether a line can only be the rest of the one above it, by the width at which the texts wrap."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame

# The narrowest gap between two words, as a part of the font size.
WORD_GAP = 0.27


def is_wrapped(frame: Frame, before: Text, after: Text, width: float) -> bool:
    """Tells whether the line above had no space for the next word."""
    word = after.search(r"^\S+")
    gap = WORD_GAP * after.size
    return word is not None and _is_too_wide(frame, before, word, width, gap)


def is_broken(frame: Frame, before: Text, after: Text, width: float) -> bool:
    """Tells whether a word goes on in the next line, because the one above had no space for its next letter."""
    letter = after.search(r"^\S")
    return letter is not None and _is_too_wide(frame, before, letter, width)


def _is_too_wide(frame: Frame, line: Text, addition: Text, width: float, gap: float = 0) -> bool:
    needed = line.right - line.left + gap
    needed += addition.right - addition.left
    return needed > width * frame.unit
