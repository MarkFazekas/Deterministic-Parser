"""Cuts a line between two columns that are so near to each other that their texts look like one."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.extraction import CharacterTable

# In units of the font size. Two columns can be as near as 0.45, while the words of one text are about 0.28 apart.
COLUMN_GAP = 0.4

# The characters of a line before and after a cut.
Parts = tuple[list[int], list[int]]


def cut_line(characters: CharacterTable, line: Sequence[int], edge: float, distance: float) -> Parts:
    """Cuts a line at a distance from an edge, in units of the font size; both parts are empty if a text is there."""
    before: list[int] = []
    after: list[int] = []
    for index in line:
        middle = (characters.left[index] + characters.right[index]) / 2
        place = edge + distance * characters.em[index]
        part = before if middle < place else after
        part.append(index)
    if before and after and not _are_columns(characters, before, after):
        return [], []
    return before, after


def _are_columns(characters: CharacterTable, before: Sequence[int], after: Sequence[int]) -> bool:
    """Tells whether the gap between two parts of a line is wider than one between two words."""
    last = max(before, key=lambda index: characters.right[index])
    first = min(after, key=lambda index: characters.left[index])
    gap = characters.left[first] - characters.right[last]
    # The letters of one text have the same size, so the smaller one is enough for two texts.
    em = min(characters.em[last], characters.em[first])
    return gap >= COLUMN_GAP * em
