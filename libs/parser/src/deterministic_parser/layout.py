"""Puts the characters of a page in reading order and finds the lines and the gaps between words."""

from itertools import pairwise, zip_longest
from math import inf
from typing import TYPE_CHECKING

from deterministic_parser.crowding import find_crowded
from deterministic_parser.wording import split_where

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.extraction import CharacterTable

# In units of the font size.
SAME_LINE = 0.4
# Letters that are spaced out inside a word are up to 0.138 apart in real documents, and words can be only 0.141 apart.
WORD_GAP = 0.14
# Where a space is drawn between them. Cells that touch may have one there too.
DRAWN_GAP = 0.05
# A wider gap is one between two texts; three spaces are narrower.
CELL_GAP = 1.0
SAME_HEIGHT = 0.1
# As a part of the font size.
SAME_SIZE = 0.05


class PageLayout:
    """The characters of a page in reading order."""

    def __init__(self, page_number: int, page_height: float, characters: CharacterTable) -> None:
        """Finds the lines."""
        order = _sort(characters)
        self.page_number = page_number
        self.page_height = page_height
        self.characters = characters.select([index for _, _, index in order])
        self._lines = [line for line, _, _ in order]
        # The characters come in the order in which they are drawn.
        self._drawn = [index for _, _, index in order]

    def list_readable(self) -> Sequence[int]:
        """Lists the characters without the cells in which texts are printed over each other."""
        everything = range(len(self.characters))
        crowded = find_crowded(self.characters, self._lines, self._drawn)
        if not crowded:
            return everything
        cells = split_where(self.is_new_cell, everything)
        return [index for cell in cells if crowded.isdisjoint(cell) for index in cell]

    def is_new_line(self, before: int, after: int) -> bool:
        """Tells whether two characters are on different lines."""
        return self._lines[before] != self._lines[after]

    def is_new_cell(self, before: int, after: int) -> bool:
        """Tells whether two characters lie clearly apart."""
        if self.is_new_line(before, after):
            return True
        return self._measure_gap(before, after) > CELL_GAP

    def find_gap(self, before: int, after: int) -> str:
        """Returns what separates two characters: a line break, a space or nothing."""
        if self.is_new_line(before, after):
            return "\n"
        limit = DRAWN_GAP if self._has_space(before, after) else WORD_GAP
        return " " if self._measure_gap(before, after) > limit else ""

    def is_even(self, line: Sequence[int]) -> bool:
        """Tells whether the characters of a line have the same size and stand at the same height."""
        characters = self.characters
        sizes = [characters.size[index] for index in line]
        baselines = [characters.baseline[index] for index in line]
        largest = max(sizes)
        is_same_size = min(sizes) >= (1 - SAME_SIZE) * largest
        height = max(baselines) - min(baselines)
        return is_same_size and height <= SAME_HEIGHT * largest

    def add_gaps(self, indexes: Sequence[int], parts: Sequence[str]) -> list[str]:
        """Adds to the text of each character the gap that follows it."""
        gaps = [self.find_gap(*pair) for pair in pairwise(indexes)]
        pairs = zip_longest(parts, gaps, fillvalue="")
        return [part + gap for part, gap in pairs]

    def _has_space(self, before: int, after: int) -> bool:
        """Tells whether two characters were drawn one after the other, with a space between them.

        Not between digits, because a number that is wrongly taken apart is worse than two that are not.
        """
        is_next = self._drawn[after] == self._drawn[before] + 1
        texts = self.characters.texts
        is_number = texts[before].isdigit() and texts[after].isdigit()
        return is_next and not is_number and bool(self.characters.follows_space[after])

    def _measure_gap(self, before: int, after: int) -> float:
        characters = self.characters
        em = max(characters.em[before], characters.em[after])
        distance = characters.start[after] - characters.end[before]
        return distance / em if em else 0


def _sort(characters: CharacterTable) -> list[tuple[int, float, int]]:
    """Returns the line, the start and the index of each character.

    Characters with nearly the same baseline are on one line. Text at another angle comes after the horizontal one.
    """
    order: list[tuple[int, float, int]] = []
    line = 0
    line_angle: float = 0
    line_baseline = -inf
    indexes = range(len(characters))
    places = zip(characters.angle, characters.baseline, indexes, strict=True)
    for angle, baseline, index in sorted(places):
        is_near = baseline - line_baseline <= SAME_LINE * characters.size[index]
        if angle != line_angle or not is_near:
            line += 1
            line_angle, line_baseline = angle, baseline
        order.append((line, characters.start[index], index))
    return sorted(order)
