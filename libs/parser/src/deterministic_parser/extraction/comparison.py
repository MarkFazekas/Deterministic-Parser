"""Compares each letter of a page with the same letters around it."""

from collections import defaultdict
from itertools import product
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.extraction.letters import Letter

# So many letters at one place are in question anyway, and comparing all of them would take too long.
MAX_NEAR = 10
# Far more than there are around a letter of any readable text.
MAX_COMPARISONS = 300
# The text and the angle of the letters in a square of the page, its column and its row.
type Square = tuple[tuple[str, int], float, float]
SQUARES_AROUND = tuple(product((-1, 0, 1), repeat=2))


class Comparison:
    """Compares the letters, in the order in which they are drawn, with those before them that repeat nothing.

    The page is split into squares, so that a letter is compared only with those in its square and beside it.
    """

    def __init__(self, letters: Sequence[Letter]) -> None:
        """Compares all letters."""
        # The first one of each letter that is repeated.
        self.originals: dict[int, int] = {}
        self.doubtful: set[int] = set()
        # All letters that PDFium may leave out because of another one near them, and those other ones too.
        self.near: set[int] = set()
        self._letters = letters
        self._squares: defaultdict[Square, list[int]] = defaultdict(list)
        # The side of the squares, for each text, because a few large letters must not make the squares of others large.
        self._sides: defaultdict[tuple[str, int], float] = defaultdict(float)
        for letter in letters:
            key = letter.text, letter.angle
            self._sides[key] = max(self._sides[key], letter.reach)
        for index, _ in enumerate(letters):
            self._add(index)

    def _add(self, index: int) -> None:
        square = self._find_square(index)
        near, is_crowded = self._find_near(index, square)
        originals = [other for other in near if self._is_repetition(index, other)]
        if originals:
            self.originals[index] = min(originals)
            return
        if near or is_crowded:
            self.doubtful.add(index)
        self._squares[square].append(index)

    def _find_near(self, index: int, square: Square) -> tuple[list[int], bool]:
        """Finds the letters that this one may repeat, and tells whether there were too many to compare all."""
        near: list[int] = []
        for count, other in enumerate(self._list_around(square)):
            if self._note_near(index, other):
                near.append(other)
            if len(near) > MAX_NEAR or count > MAX_COMPARISONS:
                return near, True
        return near, False

    def _list_around(self, square: Square) -> Iterator[int]:
        """Returns the letters in a square and in the eight that touch it."""
        key, column, row = square
        for beside, above in SQUARES_AROUND:
            around = key, column + beside, row + above
            yield from self._squares.get(around, ())

    def _note_near(self, index: int, other_index: int) -> bool:
        """Tells whether a letter may repeat another one."""
        letter, other = self._letters[index], self._letters[other_index]
        is_near = letter.is_near(other)
        if is_near or letter.may_be_left_out(other):
            self.near.update((index, other_index))
        return is_near

    def _is_repetition(self, later: int, earlier: int) -> bool:
        is_next = later == earlier + 1
        return self._letters[later].is_repetition_of(self._letters[earlier], is_next=is_next)

    def _find_square(self, index: int) -> Square:
        letter = self._letters[index]
        key = letter.text, letter.angle
        side = self._sides[key]
        return key, letter.start // side, letter.baseline // side
