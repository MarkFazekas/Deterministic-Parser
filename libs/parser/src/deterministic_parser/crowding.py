"""Finds characters that are printed over each other, so that nobody can tell which of them belong together."""

from itertools import pairwise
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
# Some programs draw the letters of a text from the last one to the first.
BACKWARDS = (-1, -1)


def find_crowded(characters: CharacterTable, lines: Sequence[int], drawn: Sequence[int]) -> set[int]:
    """Returns the characters that clearly cover a part of others on the same line.

    The characters are in reading order. The lists tell the line of each of them, and when it was drawn.
    """
    return _find_covered(characters, lines) | _find_squeezed(characters, lines, drawn)


def _find_covered(characters: CharacterTable, lines: Sequence[int]) -> set[int]:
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


def _find_squeezed(characters: CharacterTable, lines: Sequence[int], drawn: Sequence[int]) -> set[int]:
    """Returns the characters that do not fit between their neighbours, together with these.

    A digit over the gap between two words covers only a little of each of them, as two letters that are set tightly do.
    But letters of one text are drawn one after another, forwards or backwards, and this one is not.
    """
    squeezed: set[int] = set()
    steps = [after - before for before, after in pairwise(drawn)]
    for index, around in enumerate(pairwise(steps), start=1):
        is_same_line = lines[index - 1] == lines[index + 1]
        is_in_order = 1 in around or around == BACKWARDS
        if is_same_line and not is_in_order and _is_squeezed(characters, index):
            squeezed.update(range(index - 1, index + 2))
    return squeezed


def _is_squeezed(characters: CharacterTable, index: int) -> bool:
    around = slice(index - 1, index + 2)
    clear = CLEAR_OVERLAP * min(characters.em[around])
    on_the_left = characters.end[index - 1] - characters.start[index]
    on_the_right = characters.end[index] - characters.start[index + 1]
    overlaps = (on_the_left, on_the_right)
    # An overlap that is clear on one side alone is judged as one of two letters.
    is_slight = min(overlaps) > 0 and max(overlaps) <= clear
    has_accent = any(map(_is_accent, characters.texts[around]))
    return is_slight and sum(overlaps) > clear and not has_accent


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
