"""Counts the characters that only PDFium has, which are those that pdfplumber lost without a word."""

from collections import Counter
from typing import TYPE_CHECKING

from deterministic_parser.extraction.line_search import LineSearch
from deterministic_parser.extraction.units import SOFT_HYPHEN, count_units

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.extraction.overprint import Overprint
    from deterministic_parser.extraction.pdfium import PageOpinion
    from deterministic_parser.extraction.visibility import DrawnCharacter


def count_missing(drawn: Sequence[DrawnCharacter], overprint: Overprint, opinion: PageOpinion) -> int:
    """Counts the characters that PDFium has and that we did not find, visible or not.

    PDFium leaves out some of the letters that are printed twice, which would make up for lost ones. So all letters
    that have another one near them are set aside on both sides, by their places.
    """
    aside = _Aside(drawn, opinion)
    for near in sorted(overprint.near):
        aside.add(near, is_echo=near in overprint.echoes)
    compared = set(range(len(drawn))) - aside.letters
    found = count_units([drawn[index].character.text for index in compared])
    expected = Counter[int]()
    for code, positions in opinion.positions.items():
        expected[code] = len(set(positions) - aside.positions)
    # pdfplumber returns some of the soft hyphens as spaces, which we leave out.
    expected[SOFT_HYPHEN] = min(expected[SOFT_HYPHEN], found[SOFT_HYPHEN])
    return expected.total() - found.total()


class _Aside:
    """Some of our letters, and the positions of the same letters in the text of PDFium."""

    def __init__(self, drawn: Sequence[DrawnCharacter], opinion: PageOpinion) -> None:
        self.letters: set[int] = set()
        self.positions: set[int] = set()
        self._drawn = drawn
        self._opinion = opinion
        self._known: dict[object, list[int]] = {}
        self._line_search = LineSearch(opinion.list_places)

    def add(self, index: int, *, is_echo: bool) -> None:
        """Sets a letter aside; `is_echo` if its whole string may repeat another one."""
        one = self._drawn[index]
        if one.letter.has_width:
            twins = self._find_twins(one)
        else:
            twins = list(self._line_search.take(one, self.positions))
            # PDFium may have another code for the letter, so it is compared after all. But if PDFium has left out the
            # letter or its whole string, because it repeats another one, it must not make up for a lost one.
            if not (is_echo or self._line_search.is_known(one)):
                return
        self.letters.add(index)
        self.positions.update(twins)

    def _find_twins(self, one: DrawnCharacter) -> list[int]:
        place = one.character.text, one.origin, one.letter.size
        if place not in self._known:
            self._known[place] = list(self._opinion.find_units(one))
        return self._known[place]
