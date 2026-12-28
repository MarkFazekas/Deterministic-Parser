"""Looks at the gaps and the letters of a line, to tell one text from two that nearly touch."""

from math import inf, isclose
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Text

# In units of the font size. Two columns can be as near as 0.45, while the words of one text are about 0.28 apart.
COLUMN_GAP = 0.4
# A wider gap in one column looks the same as that to a stamp beside a value, also if somebody typed it with a tab.
TEXT_GAP = 1
SAME_TOP = 0.1
# As a part of the font size.
SAME_SIZE = 0.05


def split_at_gaps(line: Text, gap: float = COLUMN_GAP) -> list[Text]:
    """Splits a line where its words are further apart than those of one text."""
    parts: list[Text] = []
    rest = line
    while rest:
        word = rest.search(r"\S+$") or rest
        rest = rest.within(right=word.left)
        distance = parts[0].left - word.right if parts else inf
        if distance < gap * word.size:
            parts[0] = line.pick((word, parts[0]))
        else:
            parts.insert(0, word)
    return parts


def is_single(line: Text) -> bool:
    """Tells whether a line is one text, and not two texts beside each other or one with a raised or smaller letter."""
    if len(split_at_gaps(line, TEXT_GAP)) != 1:
        return False
    rest = line
    while rest:
        letter = rest.search(r"\S") or rest
        if not _is_alike(letter, line):
            return False
        rest = rest.within(left=letter.right)
    return True


def join_lines(lines: Iterable[Text]) -> str:
    """Joins the lines of a number, which is broken at any place if it is very long."""
    return "".join(line.text for line in lines)


def _is_alike(letter: Text, line: Text) -> bool:
    is_near = letter.top - line.top <= SAME_TOP * line.size
    return is_near and isclose(letter.size, line.size, rel_tol=SAME_SIZE)
