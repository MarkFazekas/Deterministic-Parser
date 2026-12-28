"""Compares wordings and finds them in a text that is given as one part for each character."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING
from unicodedata import normalize

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    # Tells something about two neighbours.
    IsBetween = Callable[[int, int], bool]


def squash(wording: str) -> str:
    """Leaves out what does not count when wordings are compared: gaps, and the difference between equal forms.

    NFKD gives the same answer as NFKC, but does not depend on how a letter and its accent are split.
    """
    return "".join(normalize("NFKD", wording).split())


def simplify(wording: str) -> str:
    """Leaves out also the punctuation and the difference between upper and lower case."""
    return "".join(filter(str.isalnum, squash(wording).casefold()))


class WordSearch:
    """Finds whole words, no matter where gaps and line breaks are."""

    def __init__(self, characters: Sequence[str], has_gap: IsBetween) -> None:
        """Takes the characters, and what tells whether there is a gap between two of them."""
        parts = [squash(character) for character in characters]
        self._text = "".join(parts)
        self._owners = _list_owners(parts)
        self._has_gap = has_gap

    def locate(self, wording: str) -> range | None:
        """Returns the positions of the first match that neither starts nor ends inside a word."""
        words = squash(wording)
        start = self._text.find(words) if words else -1
        while start >= 0:
            end = start + len(words)
            if self._is_edge(start) and self._is_edge(end):
                return _select_owners(self._owners, start, end)
            start = self._text.find(words, start + 1)
        return None

    def _is_edge(self, position: int) -> bool:
        if position in {0, len(self._text)}:
            return True
        both = slice(position - 1, position + 1)
        before, after = self._owners[both]
        # Half of a ligature is no word.
        if before == after:
            return False
        is_inside_word = self._text[both].isalnum()
        return not is_inside_word or self._has_gap(before, after)


def search_pattern(pattern: str, parts: Sequence[str]) -> range | None:
    """Returns the positions of the first match of a regular expression; each part ends with the gap after it."""
    compatible = [normalize("NFKC", part) for part in parts]
    match = re.search(pattern, "".join(compatible))
    if match is None or not match.group().strip():
        return None
    # A gap belongs to the character before it, which is not a part of the match.
    start = match.end() - len(match.group().lstrip())
    return _select_owners(_list_owners(compatible), start, match.end())


def split_where(is_new: IsBetween, indexes: Sequence[int]) -> list[range]:
    """Cuts a list into runs, between two neighbours for which the condition is true."""
    if not indexes:
        return []
    pairs = enumerate(pairwise(indexes), start=1)
    cuts = [place for place, pair in pairs if is_new(*pair)]
    borders = (0, *cuts, len(indexes))
    return [range(*run) for run in pairwise(borders)]


def _list_owners(parts: Sequence[str]) -> list[int]:
    """Tells for each code point to which character it belongs."""
    return [position for position, part in enumerate(parts) for _ in part]


def _select_owners(owners: Sequence[int], start: int, end: int) -> range:
    """Returns the characters to which some code points belong."""
    last = owners[end - 1]
    return range(owners[start], last + 1)
