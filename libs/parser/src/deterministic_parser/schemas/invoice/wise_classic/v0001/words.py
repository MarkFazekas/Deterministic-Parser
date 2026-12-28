"""Puts the words and the lines of a text together."""

from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Text

# In units of the font size. Two columns can be as near as 0.45, while the words of one text are about 0.28 apart.
COLUMN_GAP = 0.4


def split_at_gaps(line: Text) -> list[Text]:
    """Splits a line where its words are further apart than those of one text."""
    parts: list[Text] = []
    rest = line
    while rest:
        word = rest.search(r"\S+$") or rest
        rest = rest.within(right=word.left)
        distance = parts[0].left - word.right if parts else inf
        if distance < COLUMN_GAP * word.size:
            parts[0] = line.pick((word, parts[0]))
        else:
            parts.insert(0, word)
    return parts


def join_lines(lines: Iterable[Text]) -> str:
    """Joins the lines of a number, which is broken at any place if it is very long."""
    return "".join(line.text for line in lines)
