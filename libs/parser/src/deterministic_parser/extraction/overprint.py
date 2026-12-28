"""Finds letters that are drawn again at almost the same place, for a bold look or a shadow.

A reader sees such a letter once. Two real letters next to each other must never become one, and the narrowest of
them, such as the two in "ll", are less than a quarter of the font size apart. So only what is clear is decided here:
whatever is neither clearly a repetition nor clearly another letter is called doubtful.
"""

from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING

from deterministic_parser.extraction.comparison import Comparison
from deterministic_parser.extraction.letters import MARGIN, SAME_PLACE

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.extraction.letters import Letter, Shift
    from deterministic_parser.extraction.pdfium import PageOpinion
    from deterministic_parser.extraction.visibility import DrawnCharacter

# How much the distance between a string and its repetition may change, in units of the font size.
SAME_SHIFT = 0.02
# In units of the height of the letters: a repetition is at most this far above or below the first one.
MAX_DROP = 0.5
# PDFium compares a string with the last five, and leaves it out if both cover each other in part.
COMPARED_STRINGS = 5
LINE_HEIGHT = 1.1
# In degrees.
HALF_TURN = 180
QUARTER_TURN = 90
# A font and a size, without small differences.
type Look = tuple[str, int]
# The first letter of a string, and the positions of all of them.
type String = tuple[Letter, range]


@dataclass(frozen=True, slots=True)
class Overprint:
    """The letters of a page that are not simply there once, by their position in the drawing order."""

    repeated: set[int]
    doubtful: set[int]
    # All letters that PDFium may leave out because of another one near them, and those other ones too.
    near: set[int]
    # The letters of the strings that PDFium may leave out as a whole, and of those that they repeat.
    echoes: set[int]


def find_overprint(characters: Sequence[DrawnCharacter], opinion: PageOpinion) -> Overprint:
    """Compares the characters of a page, which are in the order in which they are drawn."""
    letters = [drawn.letter for drawn in characters]
    comparison = Comparison(letters)
    originals = comparison.originals
    strings = list(_group_strings(letters))
    # PDFium has often left out the repetitions themselves, so the first ones are measured.
    tallest = _find_tallest([characters[index] for index in originals.values()], opinion)
    doubtful = comparison.doubtful.union(*_find_unclear(letters, strings, originals, tallest))
    echoes = set[int]().union(*_find_repeated_strings(letters, strings))
    near = comparison.near | echoes
    without_width = (letter for letter in enumerate(letters) if not letter[1].has_width)
    near.update(index for index, _ in without_width)
    return Overprint(originals.keys() - doubtful, doubtful, near, echoes)


def _find_look(letter: Letter) -> Look:
    return letter.font, round(letter.size)


def _find_tallest(repeated: Sequence[DrawnCharacter], opinion: PageOpinion) -> dict[Look, float]:
    """Returns the height of the tallest of the repeated letters, for each font and size."""
    tallest: defaultdict[Look, float] = defaultdict(float)
    measured: set[tuple[Look, str]] = set()
    for drawn in repeated:
        look = _find_look(drawn.letter)
        kind = look, drawn.letter.text
        if kind not in measured:
            measured.add(kind)
            tallest[look] = max(tallest[look], _measure_height(drawn, opinion))
    return tallest


def _measure_height(drawn: DrawnCharacter, opinion: PageOpinion) -> float:
    """Returns how high the ink of a letter is above its line."""
    ink = opinion.find_ink(drawn)
    if ink is None:
        return 0
    angle = drawn.letter.angle % HALF_TURN
    width = ink.right - ink.left
    if angle == 0:
        return ink.height
    if angle == QUARTER_TURN:
        return width
    # At another angle the box is larger than the letter.
    return min(width, ink.height) / 2


def _find_unclear(
    letters: Sequence[Letter],
    strings: Sequence[range],
    originals: dict[int, int],
    tallest: dict[Look, float],
) -> Iterator[range]:
    """Finds the strings of which only a part repeats other letters, or not all of it at the same distance.

    A copy in which every "l" lies on the next "l" of the first one is no repetition of these letters. Neither is a
    string on the next line, if the font states a size that is much larger than its letters are.
    """
    for string in strings:
        repeated = [index for index in string if index in originals]
        if not repeated:
            continue
        first = letters[string.start]
        shifts = [_measure_shift(letters, index, originals) for index in repeated]
        height = tallest[_find_look(first)]
        is_whole = len(shifts) == len(string)
        if not (is_whole and _is_one_move(shifts, first.size, height)):
            yield string


def _measure_shift(letters: Sequence[Letter], index: int, originals: dict[int, int]) -> Shift:
    original = letters[originals[index]]
    return letters[index].measure_shift(original)


def _is_one_move(shifts: Sequence[Shift], em: float, height: float) -> bool:
    """Tells whether all letters have moved in the same way, and not to another line."""
    starts = [across for across, _ in shifts]
    drops = [down for _, down in shifts]
    spreads = [_measure_range(starts), _measure_range(drops)]
    lowest = max(map(abs, drops)) - MARGIN
    is_same_line = lowest <= MAX_DROP * height
    return is_same_line and max(spreads) <= SAME_SHIFT * em


def _measure_range(numbers: Sequence[float]) -> float:
    return max(numbers) - min(numbers)


def _group_strings(letters: Sequence[Letter]) -> Iterator[range]:
    start = 0
    for index, (letter, after) in enumerate(pairwise(letters), 1):
        if letter.string != after.string:
            yield range(start, index)
            start = index
    if letters:
        yield range(start, len(letters))


def _find_repeated_strings(letters: Sequence[Letter], strings: Sequence[range]) -> Iterator[range]:
    """Finds the strings that PDFium may leave out because they repeat another one, and those other ones."""
    known: defaultdict[str, deque[String]] = defaultdict(_make_queue)
    for string in strings:
        first = letters[string.start]
        last = letters[string.stop - 1]
        # A letter that is drawn with commands states a box of its own, which may be of any height.
        reach = inf if first.is_drawing else LINE_HEIGHT * first.checked_size
        text = "".join([letters[index].text for index in string])
        others = known[text]
        for other_first, other in others:
            is_level = abs(first.baseline - other_first.baseline) <= reach
            if is_level and _do_overlap(first, last, other_first):
                yield string
                yield other
        others.append((first, string))


def _make_queue() -> deque[String]:
    return deque(maxlen=COMPARED_STRINGS)


def _do_overlap(first: Letter, last: Letter, other_first: Letter) -> bool:
    """Tells whether the boxes of two equal strings have at least half of their width in common."""
    length = abs(last.start - first.start) + last.width
    distance = abs(first.start - other_first.start)
    return distance <= length / 2 + SAME_PLACE * first.checked_size
