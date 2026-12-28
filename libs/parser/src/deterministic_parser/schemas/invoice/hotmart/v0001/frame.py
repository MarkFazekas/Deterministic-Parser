"""Knows the places of the layout, which are measured from the title and in points of the unscaled page."""

from dataclasses import dataclass
from math import inf, isclose
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# The font sizes.
TITLE_SIZE = 24
USUAL = 12
TABLE_SIZE = 11
LABEL_SIZE = 10
SMALL = 8.5
LINK_SIZE = 8
SAME_SIZE = 0.2
# The left edges of the texts.
LEFT = 20
BUYER_START = 68.3
LABEL_START = 262.1
VALUE_START = 464.1
SMALL_START = 35
# No text goes on to the right of these.
SELLER_END = 239.5
CONTENT_END = 576.4
SAME_EDGE = 0.8
# How far the middles of two letters of one line can lie apart, as a part of the font size.
SAME_HEIGHT = 0.05
SPACE = 0.278
# The first and the last letter, where a smaller text may touch another one.
ENDS = (r"^\S", r"\S$")
# The first text of a page is above this.
PAGE_TOP = 90


# The shortest and the longest distance from the top of one line to the top of the next.
Distance = tuple[float, float]
# From the title to the first label below it, which stands higher if it has no value.
TITLE_TO_LABEL: Distance = (30, 36)
# The panel beside the seller is never lower than this, and it can be higher.
TITLE_TO_BUYER: Distance = (168, inf)
# Between two lines of the usual size.
LINE: Distance = (16.2, 18.4)


@dataclass(frozen=True, slots=True)
class Frame:
    """The place and the scale of a page's content."""

    start: float
    scale: float

    def place(self, distance: float) -> float:
        """Returns the place that lies this far from the left edge of the page."""
        return self.start + distance * self.scale

    def is_at(self, edge: float, distance: float) -> bool:
        """Tells whether an edge lies this far from the left edge of the page."""
        offset = abs(edge - self.place(distance))
        return offset <= SAME_EDGE * self.scale

    def has_size(self, text: Text, size: float) -> bool:
        """Tells whether a text has this font size."""
        return abs(text.size / self.scale - size) <= SAME_SIZE

    def is_text(self, text: Text, size: float, start: float, end: float = CONTENT_END) -> bool:
        """Tells whether this is a single text of this size that starts at this place and ends before the other one."""
        is_aligned = self.is_at(text.left, start)
        ends_inside = text.right <= self.place(end)
        return is_aligned and ends_inside and self.has_size(text, size) and is_single(text)

    def is_label(self, text: Text) -> bool:
        """Tells whether this is a label beside the seller."""
        return self.is_text(text, LABEL_SIZE, LABEL_START, VALUE_START)

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one text to the top of another one on the same page."""
        return (after.top - before.top) / self.scale

    def measure_width(self, text: Text) -> float:
        """Measures the width of a text."""
        return (text.right - text.left) / self.scale

    def is_below(self, before: Text, after: Text, distance: Distance) -> bool:
        """Tells whether a text stands at the right distance below another one on the same page."""
        if after.page != before.page:
            return False
        shortest, longest = distance
        return shortest <= self.measure(before, after) <= longest

    def follows(self, before: Text, after: Text, distance: Distance) -> bool:
        """Tells whether a text stands at the right distance below another one, or at the top of the next page."""
        if after.page != before.page + 1:
            return self.is_below(before, after, distance)
        return after.top <= PAGE_TOP * self.scale

    def is_wrapped(self, before: Text, after: Text, width: float) -> bool:
        """Tells whether a line can be the rest of the one above it, which had no space for the next word.

        A text without a gap is broken at any letter, and then its next part is as wide as a line.
        """
        word = after.search(r"^\S+")
        if word is None:
            return False
        space = SPACE * before.size / self.scale
        needed = self.measure_width(before) + space + self.measure_width(word)
        return needed > width


class Heading(NamedTuple):
    """The title, and the frame of the page that it belongs to."""

    frame: Frame
    title: Text


def is_single(text: Text) -> bool:
    """Tells whether a text is one cell whose letters have the same size and height, as far as it can be seen."""
    ends = [end.size for end in map(text.search, ENDS) if end]
    have_same_size = isclose(*ends, rel_tol=SAME_HEIGHT)
    if len(text.cells) != 1 or not have_same_size:
        return False
    middle = (text.top + text.bottom) / 2
    tolerance = SAME_HEIGHT * text.size
    even = text.within(top=middle - tolerance, bottom=middle + tolerance)
    return len(even.indexes) == len(text.indexes)


def find_heading(page: Text) -> Heading | None:
    """Finds the title of the first page: its largest text, below which stand a label and the label of the buyer."""
    title = max(page.cells, key=lambda cell: cell.size, default=None)
    if title is None:
        return None
    frame = _make_frame(title)
    labels = filter(frame.is_label, page.cells)
    has_label = any(frame.is_below(title, label, TITLE_TO_LABEL) for label in labels)
    usual = [cell for cell in page.cells if frame.has_size(cell, USUAL)]
    starts = [cell for cell in usual if frame.is_at(cell.left, LEFT)]
    has_buyer = any(frame.is_below(title, start, TITLE_TO_BUYER) for start in starts)
    return Heading(frame, title) if has_label and has_buyer else None


def _make_frame(title: Text) -> Frame:
    scale = title.size / TITLE_SIZE
    return Frame(title.left - LABEL_START * scale, scale)
