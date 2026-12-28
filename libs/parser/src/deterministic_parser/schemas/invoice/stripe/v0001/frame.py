"""Knows the places of the layout, which are measured from the title and in units of the usual font size."""

import re
from dataclasses import dataclass
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# As parts of the usual font size.
MARK = 0.6
SMALL = 0.833
USUAL = 1
MEDIUM = 1.5
LARGE = 2
SAME_SIZE = 0.03
# All lengths are in units of the usual font size.
SAME_EDGE = 0.15
CONTENT_WIDTH = 61.33
# From the top of one line to the top of the next, for text of the usual size and for small print.
LINE = 1.5
SMALL_LINE = 1.17
# A letter that the usual font does not have comes from another one, whose top is a little higher or lower.
SAME_DISTANCE = 0.2
# The first line of the second and every later page.
PAGE_TOP = (3.5, 4.6)
WORD_GAP = 0.28
HEADER_CELLS = 4
# The title is one of the first lines of the page.
TITLE_LINES = 3

# The first and the last letter.
ENDS = (r"^\S", r"\S$")


@dataclass(frozen=True, slots=True)
class Places:
    """The left edge of the pages' content and the usual font size, from which all places follow."""

    left: float
    unit: float

    def place(self, distance: float) -> float:
        """Returns the place that lies this far from the left edge."""
        return self.left + self.scale(distance)

    def scale(self, distance: float) -> float:
        """Returns a length in points."""
        return distance * self.unit

    @property
    def right(self) -> float:
        """The right edge of the content."""
        return self.place(CONTENT_WIDTH)

    def is_same(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= self.scale(SAME_EDGE)

    def reaches_edges(self, line: Text) -> bool:
        """Tells whether a line goes from the left to the right edge of the content."""
        starts_at_edge = self.is_same(line.left, self.left)
        return starts_at_edge and self.is_same(line.right, self.right)


class Frame(Places):
    """Tells whether lines are where the layout has them."""

    __slots__ = ()

    def has_size(self, text: Text, size: float) -> bool:
        """Tells whether a text has this font size, also at both of its ends, where another text may touch it."""
        parts = (text, *map(text.search, ENDS))
        sizes = [part.size / self.unit for part in parts if part]
        return all(abs(printed - size) <= SAME_SIZE for printed in sizes)

    def is_single(self, text: Text, size: float = USUAL) -> bool:
        """Tells whether a text has one size and no wide gap."""
        return len(text.cells) == 1 and self.has_size(text, size)

    def is_text(self, line: Text, size: float = USUAL, start: float = 0) -> bool:
        """Tells whether a line is a single text of this size that starts at this distance and ends in the content."""
        is_at_start = self.is_same(line.left, self.place(start))
        is_inside = line.right <= self.right + self.scale(SAME_EDGE)
        return is_at_start and is_inside and self.is_single(line, size)

    def is_text_between(self, line: Text, start: float, end: float) -> bool:
        """Tells whether a line is a single text of the usual size that starts at the first place and ends in time."""
        distance = (start - self.left) / self.unit
        return line.right <= end and self.is_text(line, USUAL, distance)

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one line to the top of another one on the same page."""
        return (after.top - before.top) / self.unit

    def follows(self, before: Text, after: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one on the same page."""
        measured = self.measure(before, after)
        differences = [abs(measured - usual) for usual in distances]
        is_same_page = before.page == after.page
        return is_same_page and min(differences) <= SAME_DISTANCE

    def is_block(self, lines: Sequence[Text], *distances: float) -> bool:
        """Tells whether every line stands one of these distances below the one above it."""
        pairs = pairwise(lines)
        return all(self.follows(*pair, *distances) for pair in pairs)

    def is_below(self, above: Text, line: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one, or starts the next page."""
        if above.page == line.page:
            return self.follows(above, line, *distances)
        return line.page == above.page + 1 and self.is_at_top(line)

    def is_at_top(self, line: Text) -> bool:
        """Tells whether a line is where the content of a page starts."""
        first, last = PAGE_TOP
        return first <= line.top / self.unit <= last

    def is_wrapped(self, before: Text, after: Text, limit: float) -> bool:
        """Tells whether a text can be the rest of the one above it, which had no space for the next word.

        A word that is longer than a line is broken at any letter, and then it fills its line as well.
        """
        word = after.search(r"^\S+")
        if word is None:
            return False
        width = word.right - word.left
        end = before.right + self.scale(WORD_GAP) + width
        return end > limit - self.scale(SAME_EDGE)


class Top(NamedTuple):
    """The parts by which the layout is recognised."""

    frame: Frame
    title: Text
    headline: Text
    header: Text


def find_top(page: Text) -> Top | None:
    """Finds the title, the headline with the amount, and the header of the table, by their places and sizes."""
    lines = page.lines
    for place, line in enumerate(lines[:TITLE_LINES], start=1):
        title = line.cells[0]
        frame = Frame(title.left, title.size / LARGE)
        below = lines[place:]
        headlines = [other for other in below if frame.is_text(other, MEDIUM)]
        headers = [other for other in below if _is_header(frame, other)]
        if headlines and headers and headlines[0].top < headers[0].top:
            return Top(frame, title, headlines[0], headers[0])
    return None


def squash(text: str) -> str:
    """Leaves out all gaps, because a long text is broken at any place."""
    return re.sub(r"\s", "", text)


def _is_header(frame: Frame, line: Text) -> bool:
    has_cells = len(line.cells) >= HEADER_CELLS
    return has_cells and frame.has_size(line, SMALL) and frame.reaches_edges(line)
