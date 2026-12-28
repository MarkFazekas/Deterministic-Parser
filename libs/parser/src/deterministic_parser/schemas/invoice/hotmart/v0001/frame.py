"""Knows the places of the layout, which are measured from the title and in points of the unscaled page."""

from dataclasses import dataclass
from math import inf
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
SPACE = 0.278
EURO = "€"
# The first text of a page is above this.
PAGE_TOP = 90
# A page is only continued on the next one if its text comes this near to its end, which leaves room for two lines.
SPACE_AT_THE_END = 72


# The shortest and the longest distance from the top of one line to the top of the next.
Distance = tuple[float, float]
# From the title to the first label below it, which stands higher if it has no value.
TITLE_TO_LABEL: Distance = (30, 36)
# The panel beside the seller is never lower than this, and it can be higher.
TITLE_TO_BUYER: Distance = (168, inf)
# Between two lines of the usual size.
LINE: Distance = (16.2, 18.4)


@dataclass(frozen=True, slots=True)
class Frame:  # noqa: WPS214 -- it answers every question about places
    """The place and the scale of a page's content."""

    start: float
    scale: float
    # As a part of the font size: the width of the sign of the euro that the file does not state. Then everything behind
    # the sign seems to stand further left.
    missing_width: float = 0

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
        return is_aligned and ends_inside and self.has_size(text, size) and text.is_single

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
        """Tells whether a text stands at the right distance below another one, or continues it on the next page."""
        if self.is_at_the_top(before, after):
            return self.is_full(before)
        return self.is_below(before, after, distance)

    def is_at_the_top(self, before: Text, after: Text) -> bool:
        """Tells whether a text is at the top of the page after that of another one."""
        is_next_page = after.page == before.page + 1
        return is_next_page and after.top <= PAGE_TOP * self.scale

    def is_full(self, last: Text) -> bool:
        """Tells whether a text is at the end of its page, so that the next line had no space there."""
        space = last.page_height - last.bottom
        return space <= SPACE_AT_THE_END * self.scale

    def get_end(self, text: Text) -> float:
        """Returns the right edge of an amount as it is printed."""
        if EURO not in text.text:
            return text.right
        return text.right + self.missing_width * text.size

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
