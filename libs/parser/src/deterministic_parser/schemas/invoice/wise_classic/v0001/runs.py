"""Puts the lines of a column of the table together to texts, and finds the text of an item by its middle."""

from itertools import combinations_with_replacement, pairwise
from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import (
    MOST_LINES,
    WRAPPED,
    is_at,
    is_multiple,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame

# In units of the usual font size. One more line moves the middle of a text by 0.65.
SAME_CENTER = 0.15


class Run(NamedTuple):
    """Lines of one column that follow each other closely."""

    lines: Sequence[Text]

    @property
    def top(self) -> float:
        """The top edge."""
        return self.lines[0].top

    @property
    def center(self) -> float:
        """The middle between the top and the bottom edge."""
        return (self.top + self.lines[-1].bottom) / 2

    def has_full_lines(self, end: float) -> bool:
        """Tells whether all lines but the last one reach to the left as far as an edge."""
        lefts = [line.left for line in self.lines[:-1]]
        return max(lefts, default=end) <= end


class Gap(NamedTuple):
    """The space between the middles of the items above and below another one."""

    top: float
    center: float
    bottom: float

    def has(self, run: Run) -> bool:
        """Tells whether the middle of a text is between those of the other items, and not at one of them."""
        return self.top < run.center < self.bottom


def group_lines(frame: Frame, lines: Sequence[Text]) -> list[Run]:
    """Puts the lines together that are as near as those of one text."""
    groups = [list(lines[:1])] if lines else []
    for before, after in pairwise(lines):
        if is_at(frame.measure(before, after), WRAPPED):
            groups[-1].append(after)
        else:
            groups.append([after])
    return list(map(Run, groups))


def list_gaps(frame: Frame, runs: Sequence[Run]) -> list[Gap]:
    """Lists the space around each item, whose places are known by its amount."""
    margin = SAME_CENTER * frame.unit
    centers = [run.center for run in runs]
    tops = [-inf, *(center + margin for center in centers)]
    bottoms = [center - margin for center in centers[1:]]
    bottoms.append(inf)
    places = zip(tops, centers, bottoms, strict=False)
    return [Gap(*place) for place in places]


def take_near(frame: Frame, runs: Sequence[Run]) -> list[Text]:
    """Takes the lines of the runs until a distance that is no whole number of empty lines."""
    lines = [line for run in runs for line in run.lines]
    for index, pair in enumerate(pairwise(lines), start=1):
        if not is_multiple(frame.measure(*pair), WRAPPED, MOST_LINES):
            return lines[:index]
    return lines


def is_centered(frame: Frame, run: Run, center: float) -> bool:
    """Tells whether the middle of a text is at a place."""
    return abs(run.center - center) <= SAME_CENTER * frame.unit


def find_centered(frame: Frame, runs: Sequence[Run], gap: Gap) -> Sequence[int]:
    """Returns the places of the runs that together have the middle of an item.

    They are more than one if the text has empty lines. A run beside another item is never among them.
    """
    inside = [runs.index(run) for run in runs if gap.has(run)]
    best: Sequence[int] = ()
    for first, last in combinations_with_replacement(inside, 2):
        places = range(first, last + 1)
        texts = [runs[place] for place in places]
        if _is_text(frame, texts, gap.center):
            best = max(best, places, key=len)
    return best


def _is_text(frame: Frame, runs: Sequence[Run], center: float) -> bool:
    lines = [line for run in runs for line in run.lines]
    is_whole = len(take_near(frame, runs)) == len(lines)
    return is_whole and is_centered(frame, Run(lines), center)
