"""Finds letters that are drawn again at almost the same place, for a bold look or a shadow.

A reader sees such a letter once. Two real letters next to each other must never become one, and the narrowest of
them, such as the two in "ll", are less than a quarter of the font size apart. So only what is clear is decided here:
whatever is neither clearly a repetition nor clearly another letter is called doubtful.
"""

from collections import defaultdict, deque
from dataclasses import dataclass
from itertools import pairwise, product
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

# In units of the font size. A repetition is at most this far away, in both directions.
SAME_PLACE = 0.1
# From here on nothing looks like a repetition.
OTHER_PLACE = 0.2
SAME_BASELINE = 0.02
SAME_SHIFT = 0.02
SAME_SIZE = 0.01
# In units of the width of the letter: real neighbours are further apart, however tight the text is set.
OVERLAP = 0.5
# A letter that directly follows its twin needs more to be a repetition, because it may also be a neighbour.
CLEAR_OVERLAP = 0.25
# PDFium compares a string with the last five, and leaves it out if both cover each other in part.
COMPARED_STRINGS = 5
LINE_HEIGHT = 1.1
# The later and the earlier one of two letters, by their position.
type Pair = tuple[int, int]
# How far it is from one letter to another, along the line and across it.
type Shift = tuple[float, float]
# The first letter of a string, and the positions of all of them.
type String = tuple[Letter, range]
# The text and the angle of the letters in a square of the page, its column and its row.
type Square = tuple[tuple[str, int], float, float]
SQUARES_AROUND = tuple(product((-1, 0, 1), repeat=2))
# For numbers that were rounded in different ways.
MARGIN = 0.001


class Letter(NamedTuple):
    """A letter, the way in which it is drawn, and its place when the page is turned until its text is horizontal."""

    text: str
    angle: int
    start: float
    baseline: float
    size: float
    width: float
    font: str
    # Strings on the same line follow each other without a new start, so none of them repeats another one.
    line: int
    string: int
    # Without a width all letters of a string seem to be at the same place.
    has_width: bool

    @property
    def em(self) -> float:
        """The size, also for a font that draws its letters larger than it says."""
        return max(self.size, self.width)

    def looks_like(self, other: Letter) -> bool:
        """Tells whether both have the same font and size."""
        if self.font != other.font:
            return False
        return abs(self.size - other.size) <= SAME_SIZE * self.size

    def measure_shift(self, other: Letter) -> Shift:
        """Returns how far it is from another letter, along the line and across it."""
        return self.start - other.start, self.baseline - other.baseline

    def is_level_with(self, other: Letter) -> bool:
        """Tells whether both stand on the same line."""
        return abs(self.baseline - other.baseline) <= SAME_BASELINE * self.em

    def is_near(self, other: Letter) -> bool:
        """Tells whether it is so close to another letter that one of them may repeat the other one."""
        limit = OTHER_PLACE * max(self.em, other.em)
        distances = map(abs, self.measure_shift(other))
        return max(distances) <= limit and not self.is_beside(other)

    def is_beside(self, other: Letter) -> bool:
        """Tells whether it is certainly the neighbour of another letter."""
        is_same_line = self.line == other.line
        if is_same_line and not self.can_be_placed_with(other):
            return True
        # An accent may have no width.
        width = min(self.width, other.width) or self.size
        overlap = CLEAR_OVERLAP if is_same_line else OVERLAP
        distance = abs(self.start - other.start)
        return self.is_level_with(other) and distance > overlap * width + MARGIN

    def can_be_placed_with(self, other: Letter) -> bool:
        """Tells whether the places of both are known."""
        return self.has_width and other.has_width

    def is_repetition_of(self, other: Letter, *, is_next: bool) -> bool:
        """Tells whether it certainly repeats another letter; `is_next` if no letter was drawn between them."""
        if self.line == other.line or not self.can_be_placed_with(other):
            return False
        limit = SAME_PLACE * self.em
        across, down = map(abs, self.measure_shift(other))
        if is_next and self.width and self.is_level_with(other):
            limit = min(limit, CLEAR_OVERLAP * self.width)
        distance = max(across, down) - MARGIN
        return self.looks_like(other) and distance <= limit


@dataclass(frozen=True, slots=True)
class Overprint:
    """The letters of a page that are not simply there once, by their position in the drawing order."""

    repeated: set[int]
    doubtful: set[int]
    # All letters that PDFium may leave out because of another one near them, and those other ones too.
    near: set[int]


def find_overprint(letters: Sequence[Letter]) -> Overprint:
    """Compares the letters of a page, which are in the order in which they are drawn."""
    pairs = sorted(_find_pairs(letters))
    originals, doubtful = _find_originals(letters, pairs)
    strings = list(_group_strings(letters))
    if originals:
        unclear = [string for string in strings if _is_unclear(letters, string, originals)]
        doubtful.update(*unclear)
    near: set[int] = set()
    near.update(*pairs, *_find_repeated_strings(letters, strings))
    without_width = [index for index, letter in enumerate(letters) if not letter.has_width]
    near.update(without_width)
    return Overprint(originals.keys() - doubtful, doubtful, near)


def _find_originals(
    letters: Sequence[Letter],
    pairs: Sequence[Pair],
) -> tuple[dict[int, int], set[int]]:
    """Returns the first one of each letter that is repeated, and the letters that may repeat another one."""
    originals: dict[int, int] = {}
    doubtful: set[int] = set()
    # Whether a letter repeats another one is only known after all the letters before it.
    for later, earlier in pairs:
        if later in originals or earlier in originals:
            continue
        is_next = later == earlier + 1
        if letters[later].is_repetition_of(letters[earlier], is_next=is_next):
            originals[later] = earlier
        else:
            doubtful.add(later)
    return originals, doubtful.difference(originals)


def _is_unclear(letters: Sequence[Letter], string: range, originals: dict[int, int]) -> bool:
    """Tells whether only a part of a string repeats other letters, or not all of it at the same distance.

    A copy in which every "l" lies on the next "l" of the first one is no repetition of these letters.
    """
    repeated = [index for index in string if index in originals]
    if not repeated:
        return False
    if len(repeated) < len(string):
        return True
    first, *others = repeated
    across, down = _measure_shift(letters, first, originals)
    limit = SAME_SHIFT * letters[first].em
    for index in others:
        other_across, other_down = _measure_shift(letters, index, originals)
        differences = other_across - across, other_down - down
        if max(map(abs, differences)) > limit:
            return True
    return False


def _measure_shift(letters: Sequence[Letter], index: int, originals: dict[int, int]) -> Shift:
    original = letters[originals[index]]
    return letters[index].measure_shift(original)


def _group_strings(letters: Sequence[Letter]) -> Iterator[range]:
    start = 0
    for index, (letter, after) in enumerate(pairwise(letters), 1):
        if letter.string != after.string:
            yield range(start, index)
            start = index
    if letters:
        yield range(start, len(letters))


def _find_pairs(letters: Sequence[Letter]) -> Iterator[Pair]:
    """Finds pairs with the same text at nearly the same place, the later one first.

    The page is split into squares, so that a letter is compared only with those in its square and beside it.
    """
    largest = max((letter.em for letter in letters), default=0)
    side = largest * OTHER_PLACE + MARGIN
    squares: defaultdict[Square, list[int]] = defaultdict(list)
    for index, letter in enumerate(letters):
        square = _find_square(letter, side)
        for around in _list_squares_around(square):
            for other in squares.get(around, ()):
                if letter.is_near(letters[other]):
                    yield index, other
        squares[square].append(index)


def _find_square(letter: Letter, side: float) -> Square:
    key = letter.text, letter.angle
    return key, letter.start // side, letter.baseline // side


def _list_squares_around(square: Square) -> Iterator[Square]:
    """Returns a square and the eight that touch it."""
    key, column, row = square
    for beside, above in SQUARES_AROUND:
        yield key, column + beside, row + above


def _find_repeated_strings(letters: Sequence[Letter], strings: Sequence[range]) -> Iterator[range]:
    """Finds the strings that PDFium may leave out because they repeat another one, and those other ones."""
    known: defaultdict[str, deque[String]] = defaultdict(_make_queue)
    for string in strings:
        first = letters[string.start]
        last = letters[string.stop - 1]
        reach = LINE_HEIGHT * first.em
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
    return distance <= length / 2 + SAME_PLACE * first.em
