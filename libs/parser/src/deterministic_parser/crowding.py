"""Finds characters that are printed over each other, so that nobody can tell which of them belong together."""

from typing import TYPE_CHECKING
from unicodedata import category

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.extraction import CharacterTable

# In units of the font size. Some pairs of letters, such as "To", are moved over each other by up to about 0.16.
CLEAR_OVERLAP = 0.2
# Copies that make a letter look bold are gone by now, so two equal letters this near are set very tightly.
SAME_PLACE = 0.2
# Some programs print an accent as a character of its own, over its letter.
ACCENTS = frozenset(("Mn", "Me", "Lm", "Sk"))


def find_crowded(characters: CharacterTable, lines: Sequence[int]) -> set[int]:
    """Returns the characters that clearly cover a part of another one on the same line.

    The characters are in reading order, and the list tells the line of each of them.
    """
    crowded: set[int] = set()
    # The character of the line that reaches the furthest to the right so far.
    furthest = 0
    for index, line in enumerate(lines):
        is_new_line = line != lines[furthest]
        if index != furthest and not is_new_line and _is_crowded(characters, furthest, index):
            crowded |= {furthest, index}
        if is_new_line or characters.end[index] > characters.end[furthest]:
            furthest = index
    return crowded


def _is_crowded(characters: CharacterTable, before: int, after: int) -> bool:
    em = min(characters.em[before], characters.em[after])
    end = min(characters.end[before], characters.end[after])
    start = characters.start[after]
    if end - start <= CLEAR_OVERLAP * em:
        return False
    texts = {characters.texts[before], characters.texts[after]}
    across = start - characters.start[before]
    down = abs(characters.baseline[after] - characters.baseline[before])
    is_same_place = max(across, down) <= SAME_PLACE * em
    is_repeated = len(texts) == 1 and is_same_place
    return not is_repeated and not any(map(_is_accent, texts))


def _is_accent(text: str) -> bool:
    return all(category(letter) in ACCENTS for letter in text)
