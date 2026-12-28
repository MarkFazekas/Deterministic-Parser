"""Measures the distances between lines, which tell what belongs together."""

from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# All distances are from the top of one line to the top of the next, in units of the font size.
# Lines that are nearer than this do not follow each other; they are of two texts that run into each other.
SHORTEST_DISTANCE = 0.9


def measure_distance(before: Text | None, after: Text | None) -> float:
    """Measures the distance of two lines; nothing is near a line on another page."""
    if before is None or after is None or before.page != after.page:
        return inf
    return (after.top - before.top) / after.size


def drop_crowded(lines: Sequence[Text]) -> list[Text]:
    """Leaves out the lines of a block that are too close to a neighbour, so that they stay leftovers."""
    above = (None, *lines)
    below = (*lines[1:], None)
    neighbours = zip(above, lines, below, strict=False)
    return [group[1] for group in neighbours if not _is_crowded(*group)]


def _is_crowded(before: Text | None, line: Text, after: Text | None) -> bool:
    nearest = min(measure_distance(before, line), measure_distance(line, after))
    return nearest < SHORTEST_DISTANCE
