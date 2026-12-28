"""Compares wordings and finds them in a text that is given as one part for each character."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING
from unicodedata import combining, normalize

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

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


class WordingSet:
    """Some wordings, each of which is simplified only once, so that many texts can be compared with them."""

    def __init__(self, wordings: Iterable[str]) -> None:
        """Takes the wordings."""
        self._exact = set(map(_join_letters, wordings))
        self._lowered = {wording.casefold() for wording in self._exact}
        self._longest = max(map(len, self._lowered), default=0)

    def starts(self, text: str) -> bool:
        """Tells whether a text starts with one of the wordings, as whole words.

        In upper or lower case it only counts if no other word follows directly. So "DUE DATE: 17" starts with "Due
        date", but "Tax document" is another wording than "TAX".
        """
        plain = _drop_accents(text)
        start = ""
        for word in re.finditer(r"[^\W_]+", plain):
            start += word.group()
            if len(start) > self._longest:
                return False
            following = plain[word.end() :].lstrip()
            is_whole = not following[:1].isalpha()
            if start in self._exact:
                return True
            if is_whole and start.casefold() in self._lowered:
                return True
        return False


def _join_letters(wording: str) -> str:
    return "".join(re.findall(r"[^\W_]+", _drop_accents(wording)))


def _drop_accents(wording: str) -> str:
    letters = [letter for letter in normalize("NFKD", wording) if not combining(letter)]
    return "".join(letters)


def _squash_case(wording: str) -> str:
    return squash(wording).casefold()


class WordSearch:
    """Finds whole words, no matter where gaps and line breaks are."""

    def __init__(self, characters: Sequence[str], has_gap: IsBetween, *, any_case: bool = False) -> None:
        """Takes the characters, and what tells whether there is a gap between two of them."""
        self._simplify = _squash_case if any_case else squash
        parts = [self._simplify(character) for character in characters]
        self._text = "".join(parts)
        self._owners = _list_owners(parts)
        self._has_gap = has_gap

    def locate(self, wording: str) -> range | None:
        """Returns the positions of the first match that neither starts nor ends inside a word."""
        words = self._simplify(wording)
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
