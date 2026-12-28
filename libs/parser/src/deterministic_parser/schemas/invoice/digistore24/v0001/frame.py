"""Knows the places of the layout, which are measured from the number of the page and in units of the usual font size."""

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# All lengths are in units of the usual font size.
SAME_EDGE = 0.15
# As parts of the usual font size.
SMALL = 0.75
SELLER = 0.875
USUAL = 1
LARGE = 1.75
SAME_SIZE = 0.03
# From the left edge of the page's content to the edges of its parts.
CONTENT_WIDTH = 63.07
PAGE_NUMBER_END = 63.98
SELLER_START = 47.87
DESCRIPTION_START = 10.51
# From the top of one line to the top of the next, for text of the usual size. The places are rounded to 0.1.
LINE = 1.25
SAME_DISTANCE = 0.12
# The text of a page starts here, or a line lower: below a repeated header, and where the totals come first.
ROW_TOP = 3.7
PAGE_TOPS = (2.42, ROW_TOP)
# A space.
WORD_GAP = 0.32

# The first and the last letter.
ENDS = (r"^\S", r"\S$")
PAGE_NUMBER = re.compile(r"\D{0,20}\b(?P<number>[0-9]+)\s?/\s?(?P<count>[0-9]+)")


@dataclass(frozen=True, slots=True)
class Frame:
    """The place and the size of a page's content."""

    left: float
    unit: float

    def place(self, distance: float) -> float:
        """Returns the place that lies this far from the left edge."""
        return self.left + distance * self.unit

    def is_same(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= SAME_EDGE * self.unit

    def has_size(self, text: Text, size: float) -> bool:
        """Tells whether a text has this font size, also at both of its ends, where another text may touch it."""
        parts = (text, *map(text.search, ENDS))
        sizes = [part.size / self.unit for part in parts if part]
        return all(abs(printed - size) <= SAME_SIZE for printed in sizes)

    def is_single(self, line: Text, size: float = USUAL) -> bool:
        """Tells whether a line has only one text, which has this size."""
        return self.has_size(line, size) and len(line.cells) == 1

    def reaches_end(self, line: Text) -> bool:
        """Tells whether a line of the usual size ends at the right edge of the content."""
        end = self.place(CONTENT_WIDTH)
        return self.has_size(line, USUAL) and self.is_same(line.right, end)

    def is_text(self, line: Text, size: float = USUAL, start: float = 0) -> bool:
        """Tells whether a line is a single text of this size that starts at this place and ends in the content."""
        if not self.is_single(line, size):
            return False
        width = (line.right - self.left) / self.unit
        is_inside = width <= CONTENT_WIDTH + SAME_EDGE
        return is_inside and self.is_same(line.left, self.place(start))

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one line to the top of another one on the same page."""
        return (after.top - before.top) / self.unit

    def measure_width(self, text: Text) -> float:
        """Measures the width of a text."""
        return (text.right - text.left) / self.unit

    def follows(self, before: Text, after: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one, or at the top of the next page."""
        if after.page == before.page:
            return is_near(self.measure(before, after), distances)
        is_next = after.page == before.page + 1
        return is_next and is_near(after.top / self.unit, PAGE_TOPS)

    def is_wrapped(self, before: Text, after: Text, width: float) -> bool:
        """Tells whether a line can be the rest of the one above it, which had no space for the next word.

        A text without a gap is broken at any letter, and then it fills its line as well.
        """
        word = after.search(r"^\S+")
        if word is None or not self.follows(before, after, LINE):
            return False
        needed = self.measure_width(before) + WORD_GAP + self.measure_width(word)
        return needed > width


class Heading(NamedTuple):
    """The title, and the frame of the page that it belongs to."""

    frame: Frame
    title: Text


def is_near(distance: float, distances: Sequence[float]) -> bool:
    """Tells whether a distance is one of those of the layout."""
    return any(abs(distance - usual) <= SAME_DISTANCE for usual in distances)


def find_heading(page: Text) -> Heading | None:
    """Finds the title of the first page, and the page number that stands at the right distance from it."""
    for number in find_page_numbers(page):
        frame = _make_frame(number)
        titles = [line for line in page.lines if frame.is_text(line, LARGE)]
        if titles:
            return Heading(frame, titles[0])
    return None


def find_page_numbers(page: Text) -> list[Text]:
    """Finds the texts that may be the number of the page, from the bottom up. A browser may add another one."""
    ends = [line.cells[-1] for line in reversed(page.lines)]
    return [end for end in ends if PAGE_NUMBER.fullmatch(end.text)]


def _make_frame(page_number: Text) -> Frame:
    """Measures the page by its number, which stands at the bottom right in small print."""
    unit = page_number.size / SMALL
    return Frame(page_number.right - PAGE_NUMBER_END * unit, unit)
