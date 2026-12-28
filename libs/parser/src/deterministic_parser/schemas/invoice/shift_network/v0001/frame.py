"""Knows the places of the layout, which are measured from the header of the table in units of the usual font size."""

from dataclasses import dataclass, field
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# All lengths are in units of the usual font size.
SAME_EDGE = 0.075
# As parts of the usual font size.
USUAL = 1
CLOSING = 1.0833
HEADING = 1.25
TITLE = 2
SAME_SIZE = 0.03
# From the left edge of the labels to the left edges of the other texts, and to the right edges of the numbers.
LABELS = 0
BLOCK = 0.25
HEADING_START = 0.417
CLOSING_START = -0.25
END = 53.667
HEADER_END = 53.583
# From the top of one line to the top of the next. A letter of another font moves the top of a line a little.
LINE = 1.167
CLOSING_LINE = 1.25
SAME_DISTANCE = 0.09
TITLE_TO_LABELS = 2.877
# A table that continues on another page starts there with its heading, which stands a little lower than the title.
TITLE_TO_PAGE_TOP = 0.178
COLUMN_COUNT = 4
# Two columns are at least this far apart, which is more than a space.
NARROWEST_GAP = 0.4
# A space.
WORD_GAP = 0.28

# The first and the last letter.
ENDS = (r"^\S", r"\S$")
FIRST_WORD = r"^\S+"


@dataclass(frozen=True, slots=True)
class Frame:
    """The place and the size of the content of the pages."""

    left: float
    top: float
    unit: float
    # Nothing goes on at the next page until the pages are known.
    flow: TextFlow = field(default_factory=lambda: TextFlow({}))

    def place(self, distance: float) -> float:
        """Returns the place that lies this far from the left edge."""
        return self.left + distance * self.unit

    def is_same(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= SAME_EDGE * self.unit

    def is_at(self, edge: float, distance: float) -> bool:
        """Tells whether an edge lies this far from the left edge."""
        return self.is_same(edge, self.place(distance))

    def has_size(self, text: Text, size: float) -> bool:
        """Tells whether a text has this font size, also at both of its ends, where another text may touch it."""
        parts = (text, *map(text.search, ENDS))
        sizes = [part.size / self.unit for part in parts if part]
        return all(abs(printed - size) <= SAME_SIZE for printed in sizes)

    def is_single(self, text: Text, size: float = USUAL) -> bool:
        """Tells whether this is a single text of this size."""
        return text.is_single and self.has_size(text, size)

    def is_text(self, text: Text, start: float, size: float = USUAL) -> bool:
        """Tells whether this is a single text that starts at this place and ends in the content."""
        if text.right > self.place(END + SAME_EDGE):
            return False
        return self.is_single(text, size) and self.is_at(text.left, start)

    def measure_width(self, text: Text) -> float:
        """Measures the width of a text."""
        return (text.right - text.left) / self.unit

    def follows(self, before: Text, after: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one on the same page."""
        if after.page != before.page:
            return False
        distance = (after.top - before.top) / self.unit
        return is_near(distance, distances)

    def is_first(self, line: Text, distance: float = TITLE_TO_PAGE_TOP, tolerance: float = SAME_DISTANCE) -> bool:
        """Tells whether a line stands at the top of a page, this far below the place of the title on the first one."""
        place = self.top + distance * self.unit
        return abs(line.top - place) <= tolerance * self.unit

    def is_wrapped(self, before: Text, after: Text, width: float) -> bool:
        """Tells whether a line can be the rest of the one above it, which had no space for the next word.

        A long word is broken at any letter, and then it fills its line as well.
        """
        word = after.search(FIRST_WORD)
        if word is None or not _is_reached(self, before, after):
            return False
        needed = self.measure_width(before) + self.measure_width(word)
        return needed + WORD_GAP > width


class Heading(NamedTuple):
    """The lines that tell the layout, and the frame that they give."""

    frame: Frame
    title: Text
    labels: Text
    header: Text


def is_near(distance: float, distances: Sequence[float]) -> bool:
    """Tells whether a distance is one of those of the layout."""
    return any(abs(distance - usual) <= SAME_DISTANCE for usual in distances)


def _is_reached(frame: Frame, before: Text, after: Text) -> bool:
    """Tells whether a text comes to a line: always on its own page, and on the next one only if its own is full."""
    if before.page == after.page:
        return True
    return frame.flow.goes_on(before, after, CLOSING_LINE * frame.unit)


def find_heading(page: Text) -> Heading | None:
    """Finds the title right above the labels of the box, and the header of the table below them."""
    lines = page.lines
    for place, (title, labels) in enumerate(pairwise(lines)):
        # The size of the title is enough to rule out nearly every line of other documents.
        frame = Frame(0, title.top, title.size / TITLE)
        if frame.unit and _is_title(frame, title, labels):
            return _find_table(frame, title, labels, lines[place + 2 :])
    return None


def _is_title(frame: Frame, title: Text, labels: Text) -> bool:
    if not frame.is_single(title, TITLE):
        return False
    return frame.has_size(labels, USUAL) and frame.follows(title, labels, TITLE_TO_LABELS)


def _find_table(top: Frame, title: Text, labels: Text, lines: Sequence[Text]) -> Heading | None:
    for line in lines:
        if len(line.cells) == COLUMN_COUNT and top.has_size(line, HEADING):
            left = line.left - BLOCK * top.unit
            frame = Frame(left, top.top, top.unit)
            is_complete = frame.is_at(line.right, HEADER_END)
            return Heading(frame, title, labels, line) if is_complete else None
    return None
