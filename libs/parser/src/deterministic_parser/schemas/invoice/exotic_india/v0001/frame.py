"""Knows the places of the layout, which are measured from the title and in units of its size."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# All lengths are in units. A page that is printed at its normal size has one unit in each point.
TITLE_SIZE = 18
ROW_SIZE = 10.5
USUAL_SIZE = 9.75
SMALL_SIZE = 9
SAME_SIZE = 0.2
# The content stands in the middle of the page, and so does the title.
WIDTH = 405
HALF_WIDTH = 202.5
SAME_EDGE = 0.6
# The last letter of a spaced text has a space of its own, which nobody sees.
SPACED_EDGE = 1.2
# From the top of one line to the top of the next, inside a text and between two parts. Fonts of the same size have
# their tops at slightly different heights, so the distance of two sizes varies.
SAME_DISTANCE = 0.8
# A line can end this far before the edge although the next word had no space.
SPACE_LEFT = 2
WORD_GAP = 0.26
# A line can end behind a hyphen too.
FIRST_WORD = r"^(?:[^\s-]+-?|-)"
# In points, because the margin of a printed page does not depend on the size of its content.
PAGE_MARGIN = 28.8
# The same below the content. A line is never nearer to the end of the page.
LOWER_MARGIN = 35
# From the margin to the top of the first line, if that starts a part or if it continues a text.
LONGEST_TO_PART = 24
LONGEST_TO_TEXT = 6


class Frame(NamedTuple):  # noqa: WPS214 -- every place is measured here
    """The place and the size of the content, which are the same on every page."""

    middle: float
    unit: float

    @property
    def left(self) -> float:
        """The left edge of the content."""
        return self.middle - HALF_WIDTH * self.unit

    @property
    def right(self) -> float:
        """The right edge of the content."""
        return self.middle + HALF_WIDTH * self.unit

    def is_single(self, text: Text, size: float) -> bool:
        """Tells whether this is only one text, which has this size."""
        difference = abs(text.size - size * self.unit)
        return text.is_single and difference <= SAME_SIZE * self.unit

    def is_same(self, edge: float, other: float, tolerance: float = SAME_EDGE) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= tolerance * self.unit

    def is_left(self, text: Text) -> bool:
        """Tells whether a text starts at the left edge of the content."""
        return self.is_same(text.left, self.left)

    def is_centered(self, text: Text, tolerance: float = SAME_EDGE) -> bool:
        """Tells whether a text stands in the middle of the content."""
        return self.is_same(find_middle(text), self.middle, tolerance)

    def is_prose(self, line: Text) -> bool:
        """Tells whether a line is of the usual size and stands in the middle."""
        return self.is_single(line, USUAL_SIZE) and self.is_centered(line)

    def is_at(self, before: Text, after: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one on the same page."""
        if before.page != after.page:
            return False
        distance = (after.top - before.top) / self.unit
        return any(abs(distance - usual) <= SAME_DISTANCE for usual in distances)

    def starts_page(self, before: Text, after: Text) -> bool:
        """Tells whether a line is where the first part of the next page starts."""
        return self._is_on_top(before, after, LONGEST_TO_PART)

    def continues(self, before: Text, after: Text, distance: float) -> bool:
        """Tells whether a line is the next one of a text, which goes on on the next page only if this one is full."""
        if before.page == after.page:
            return self.is_at(before, after, distance)
        if not self._is_on_top(before, after, LONGEST_TO_TEXT):
            return False
        flow = TextFlow.between((before, after), (PAGE_MARGIN, LOWER_MARGIN))
        return flow.goes_on(before, after, distance * self.unit)

    def _is_on_top(self, before: Text, after: Text, longest: float) -> bool:
        is_next = after.page == before.page + 1
        return is_next and after.top <= PAGE_MARGIN + longest * self.unit


class Start(NamedTuple):
    """The title and the heading of the items, which tell the places of everything else."""

    frame: Frame
    title: Text
    heading: Text


def find_middle(text: Text) -> float:
    """Returns the middle between the left and the right edge."""
    return (text.left + text.right) / 2


def find_start(page: Text) -> Start | None:
    """Finds a title in the middle of the page, and below it a heading at the left edge of the content."""
    lines = page.lines
    for place, title in enumerate(lines):
        frame = Frame(find_middle(title), title.size / TITLE_SIZE)
        if frame.is_single(title, TITLE_SIZE):
            heading = _find_heading(frame, lines[place + 1 :])
            if heading:
                return Start(frame, title, heading)
    return None


def _find_heading(frame: Frame, lines: Sequence[Text]) -> Text | None:
    for line in lines:
        is_left = frame.is_left(line) and not frame.is_centered(line)
        if is_left and frame.is_single(line, USUAL_SIZE):
            return line
    return None


def is_wrapped(frame: Frame, before: Text, after: Text, width: float) -> bool:
    """Tells whether a line can be the rest of the one above it, which had no space for the next word."""
    word = after.search(FIRST_WORD)
    if word is None:
        return False
    gap = 0 if before.text.endswith("-") else WORD_GAP * before.size
    needed = _measure(before) + gap + _measure(word)
    return needed > (width - SPACE_LEFT) * frame.unit


def _measure(text: Text) -> float:
    return text.right - text.left


def is_word(text: Text) -> bool:
    """Tells whether a text has no space."""
    return " " not in text.text
