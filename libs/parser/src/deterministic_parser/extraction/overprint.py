"""Finds characters that are printed twice at nearly the same place, for a bold look or a shadow."""

from math import inf
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable

# In points. It may join two narrow letters of a tiny text, which does no harm where both sides are counted this way.
SAME_PLACE = 1.5


class Placed(NamedTuple):
    """A letter and the place where it starts."""

    text: str
    across: float
    down: float

    def is_level_with(self, other: Placed) -> bool:
        """Tells whether an earlier letter in the order of the text and the place has the same text and `across`."""
        distance = self.across - other.across
        return self.text == other.text and distance <= SAME_PLACE


def find_distinct(letters: Iterable[Placed]) -> list[Placed]:
    """Returns the letters without those that repeat another one."""
    distinct: list[Placed] = []
    # The letters before this one in the order of the text and the place, as far as they can be at the same place.
    near: list[Placed] = []
    for letter in sorted(letters):
        near = [other for other in near if letter.is_level_with(other)]
        distances = [abs(letter.down - other.down) for other in near]
        if min(distances, default=inf) > SAME_PLACE:
            near.append(letter)
            distinct.append(letter)
    return distinct
