"""Finds characters in the text of PDFium of which only the line is known, because their font states no widths."""

from bisect import bisect_left, bisect_right
from math import inf
from typing import TYPE_CHECKING

from deterministic_parser.extraction.geometry import Direction
from deterministic_parser.extraction.units import Unit, find_equal_codes, split_units

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from deterministic_parser.extraction.visibility import DrawnCharacter

type ListPlaces = Callable[[int], Sequence[Unit]]
# The baseline of a character, and its position.
type Level = tuple[float, int]
# In units of the font size. The direction of a line is known in whole degrees only, so its end may be a little off.
LINE_TOLERANCE = 0.3


class LineSearch:
    """Finds each character of PDFium once."""

    def __init__(self, list_places: ListPlaces) -> None:
        """Takes a function that returns the places of a code."""
        self._list_places = list_places
        # The characters with a code, for a direction of the text, from the top down.
        self._levels: dict[tuple[int, int], list[Level]] = {}
        # Those that were not found yet.
        self._remaining: dict[tuple[int, int], list[Level]] = {}

    def is_known(self, drawn: DrawnCharacter) -> bool:
        """Tells whether PDFium has the same character on the same line, found already or not."""
        angle = drawn.letter.angle
        codes = split_units(drawn.character.text)
        every_level = [self._list_levels(code, angle) for code in codes]
        return any(_find_line(levels, drawn) for levels in every_level)

    def take(self, drawn: DrawnCharacter, taken: set[int]) -> Iterator[int]:
        """Finds the same character anywhere on the same line, unless it is taken; there may be none."""
        angle = drawn.letter.angle
        for code in split_units(drawn.character.text):
            levels = self._list_levels(code, angle)
            if (code, angle) not in self._remaining:
                self._remaining[code, angle] = levels.copy()
            remaining = self._remaining[code, angle]
            line = _find_line(remaining, drawn)
            for _ in line:
                _, position = remaining.pop(line.start)
                if position not in taken:
                    yield position
                    break

    def _list_levels(self, code: int, angle: int) -> list[Level]:
        key = code, angle
        if key not in self._levels:
            direction = Direction(angle, 1)
            levels = []
            for equal in find_equal_codes(code):
                for across, down, position in self._list_places(equal):
                    _, baseline = direction.turn(across, down)
                    levels.append((baseline, position))
            self._levels[key] = sorted(levels)
        return self._levels[key]


def _find_line(levels: Sequence[Level], drawn: DrawnCharacter) -> range:
    """Returns which of the characters are on the same line as one of ours."""
    direction = Direction(drawn.letter.angle, 1)
    _, baseline = direction.turn(*drawn.origin)
    reach = LINE_TOLERANCE * drawn.letter.size
    highest = baseline + reach
    first = bisect_left(levels, (baseline - reach,))
    end = bisect_right(levels, (highest, inf))
    return range(first, end)
