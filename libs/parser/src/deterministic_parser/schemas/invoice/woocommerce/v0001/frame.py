"""Knows the edges of the content and measures the distances in it."""

from dataclasses import dataclass
from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

# All lengths are in points at the usual scale.
USUAL_SIZE = 9
SAME_SIZE = 0.1
TOLERANCE = 0.6
# A browser rounds the places of the lines down in steps of 0.75.
ROUNDED_DOWN = 0.95
ROUNDED_UP = 0.35
# From the top of one line of a text to the top of the next.
LINE = 13.5
# From the left edge of the first column to that of the second one. It is less if a price needs much space.
WIDEST_COLUMN = 289.1
NARROWEST_COLUMN = 200
QUANTITY_WIDTH = 96.4
# What is between the texts of two columns.
COLUMN_GAP = 7.5
# Between two words, as a part of the font size.
WORD_GAP = 0.26
HEADER_CELLS = 3


@dataclass(frozen=True, slots=True)
class Frame:  # noqa: WPS214 -- every place is measured here
    """The left edges of the columns of the table and the scale."""

    left: float
    quantity: float
    price: float
    unit: float

    @property
    def description_width(self) -> float:
        """The space for a description."""
        return (self.quantity - self.left) / self.unit - COLUMN_GAP

    def place(self, distance: float) -> float:
        """Returns the place at a distance from the left edge of the first column."""
        return self.left + distance * self.unit

    def is_near(self, edge: float, other: float, tolerance: float = TOLERANCE) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= tolerance * self.unit

    def is_text(self, text: Text, left: float, size: float = USUAL_SIZE) -> bool:
        """Tells whether this is a single text of a size that starts at an edge."""
        if not text or not text.is_single:
            return False
        is_same_size = self.is_near(text.size, size * self.unit, SAME_SIZE)
        return is_same_size and self.is_near(text.left, left)

    def is_block(self, lines: Lines, left: float) -> bool:
        """Tells whether the lines are single texts at an edge that follow each other."""
        are_texts = [self.is_text(line, left) for line in lines]
        return all(are_texts) and self.are_lines(lines)

    def are_lines(self, lines: Lines) -> bool:
        """Tells whether each line is the next one below another."""
        are_next = [self.follows(*pair, LINE) for pair in pairwise(lines)]
        return all(are_next)

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one line to the top of another one on the same page."""
        return (after.top - before.top) / self.unit

    def follows(self, before: Text, after: Text, distance: float) -> bool:
        """Tells whether a line stands at a distance below another one."""
        if before.page != after.page:
            return False
        return is_rounded(self.measure(before, after) - distance)

    def starts_page(self, line: Text, distance: float) -> bool:
        """Tells whether a line is at a distance from the upper edge of its page."""
        return is_rounded(line.top / self.unit - distance)

    def is_wrapped(self, before: Text, after: Text, width: float) -> bool:
        """Tells whether a line had no space for the first word of the next one."""
        word = after.search(r"^\S+")
        gap = WORD_GAP * before.size
        return self._needs_more(before, word, width, gap)

    def is_broken(self, before: Text, after: Text, width: float) -> bool:
        """Tells whether a line had no space for the next letter of a long word."""
        letter = after.search(r"^\S")
        return self._needs_more(before, letter, width)

    def _needs_more(self, before: Text, addition: Text | None, width: float, gap: float = 0) -> bool:
        if addition is None:
            return False
        needed = _measure(before) + gap + _measure(addition)
        return needed > (width - TOLERANCE) * self.unit


def is_rounded(difference: float) -> bool:
    """Tells whether a distance differs from the usual one only by the rounding of the browser."""
    return -ROUNDED_DOWN <= difference <= ROUNDED_UP


def find_header(page: Text) -> Text | None:
    """Finds the line with the headers of the table, whatever their wording is."""
    return next(filter(find_frame, page.lines), None)


def find_frame(line: Text) -> Frame | None:
    """Measures the columns, if the line has a text at the start of each of them."""
    cells = line.cells
    are_single = [cell.is_single for cell in cells]
    if len(cells) != HEADER_CELLS or not all(are_single):
        return None
    description, quantity, price = (cell.left for cell in cells)
    unit = line.size / USUAL_SIZE
    frame = Frame(description, quantity, price, unit)
    return frame if _has_usual_columns(frame) else None


def _has_usual_columns(frame: Frame) -> bool:
    first_width = (frame.quantity - frame.left) / frame.unit
    is_usual = NARROWEST_COLUMN <= first_width <= WIDEST_COLUMN + TOLERANCE
    price = frame.quantity + QUANTITY_WIDTH * frame.unit
    return is_usual and frame.is_near(frame.price, price)


def _measure(text: Text) -> float:
    return text.right - text.left
