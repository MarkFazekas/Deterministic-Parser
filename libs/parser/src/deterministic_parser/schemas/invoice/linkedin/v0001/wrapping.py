"""Tells whether the width of a column explains why a text goes on in the next line.

The layout breaks a text only where the next word does not fit, and a word only where its next letter does not fit. So a
stray text below a short value is no part of it, and a code or an address that is broken inside can be joined again.
"""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

# A line can also be broken behind a hyphen.
WORD = r"^\S[^\s-]*-?"
LETTER = r"^\S"
# As a part of the font size.
SPACE = 0.2
TOLERANCE = 0.2


def is_wrapped(lines: Lines, right: float) -> bool:
    """Tells whether each line is full, so that the first word of the next one did not fit before the right edge."""
    pairs = pairwise(lines)
    return all(_is_full(before, after, right) for before, after in pairs)


def join_code(lines: Lines, right: float) -> str | None:
    """Joins the lines of a text without spaces, if it is broken only where the next letter did not fit."""
    joined = "".join(line.text for line in lines)
    pairs = pairwise(lines)
    are_broken = [_is_broken(before, after, right) for before, after in pairs]
    is_code = all(are_broken) and " " not in joined
    return joined if is_code else None


def _is_full(before: Text, after: Text, right: float) -> bool:
    """Tells whether the first word of the next line did not fit."""
    has_hyphen = before.text.endswith("-")
    space = 0 if has_hyphen else SPACE * before.size
    end = before.right + space + _measure(after, WORD)
    return end > right - TOLERANCE


def _is_broken(before: Text, after: Text, right: float) -> bool:
    """Tells whether a word goes on in the next line, because its next letter or the part behind a hyphen did not fit."""
    if before.text.endswith("-"):
        return _is_full(before, after, right)
    return before.right + _measure(after, LETTER) > right - TOLERANCE


def _measure(line: Text, pattern: str) -> float:
    """Measures how wide the start of a line is."""
    start = line.search(pattern)
    return start.right - start.left if start else 0
