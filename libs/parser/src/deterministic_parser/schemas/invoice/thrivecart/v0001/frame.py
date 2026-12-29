"""Knows the edges of the content and measures the distances in it."""

from dataclasses import dataclass
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import AMOUNT, DESCRIPTION

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

# All lengths are in points at the usual scale. The PDFs have the same distances up to about half a point.
USUAL_SIZE = 9.6
SAME_SIZE = 0.1
TOLERANCE = 0.6
# A right edge depends on the widths of the last letter, and on the space behind it.
RIGHT_TOLERANCE = 1
WIDTH = 474.2
# The table and the date are a little narrower than the rest.
INDENT = 3
HEADER_CELLS = 2
# The narrowest gap between two words, as a part of the font size. It is for two lines that have only one word each.
WORD_GAP = 0.26
# A line can also end behind a hyphen.
FIRST_WORD = r"^(?:[^\s-]+-?|-)"
FIRST_LETTER = r"^\S"


@dataclass(frozen=True, slots=True)
class Frame:  # noqa: WPS214 -- every place is measured here
    """The left edge of the content and its scale."""

    left: float
    unit: float

    @property
    def right(self) -> float:
        """The right edge of the content."""
        return self.place(WIDTH)

    def place(self, distance: float) -> float:
        """Returns the place at a distance from the left edge."""
        return self.left + distance * self.unit

    def is_near(self, edge: float, other: float, tolerance: float = TOLERANCE) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= tolerance * self.unit

    def is_text(self, text: Text, size: float) -> bool:
        """Tells whether this is a single text of a size."""
        if not text or not text.is_single:
            return False
        return self.is_near(text.size, size * self.unit, SAME_SIZE)

    def are_texts(self, lines: Lines, size: float) -> bool:
        """Tells whether each line is a single text of a size."""
        return all(self.is_text(line, size) for line in lines)

    def starts_at(self, text: Text, indent: float) -> bool:
        """Tells whether a text starts at a distance from the left edge."""
        return self.is_near(text.left, self.place(indent))

    def ends_at(self, text: Text, indent: float) -> bool:
        """Tells whether a text ends at a distance from the right edge."""
        edge = self.place(WIDTH - indent)
        return self.is_near(text.right, edge, RIGHT_TOLERANCE)

    def are_right(self, lines: Lines) -> bool:
        """Tells whether each line ends at the right edge."""
        return all(self.ends_at(line, 0) for line in lines)

    def is_column(self, lines: Lines, size: float, distance: float) -> bool:
        """Tells whether the lines are a block at the right edge."""
        return self.is_block(lines, size, distance) and self.are_right(lines)

    def is_centered(self, text: Text) -> bool:
        """Tells whether a text stands in the middle."""
        middle = (text.left + text.right) / 2
        return self.is_near(middle, self.place(WIDTH / 2), RIGHT_TOLERANCE)

    def measure(self, before: Text, after: Text) -> float:
        """Measures from the top of one line to the top of another one on the same page."""
        return (after.top - before.top) / self.unit

    def follows(self, before: Text, after: Text, *distances: float) -> bool:
        """Tells whether a line stands one of these distances below another one."""
        if before.page != after.page:
            return False
        measured = self.measure(before, after)
        differences = [abs(measured - distance) for distance in distances]
        return min(differences) <= TOLERANCE

    def is_block(self, lines: Lines, size: float, distance: float) -> bool:
        """Tells whether the lines are single texts of a size that follow each other at a distance."""
        are_even = [self.follows(*pair, distance) for pair in pairwise(lines)]
        return self.are_texts(lines, size) and all(are_even)

    def is_wrapped(self, before: Text, after: Text, width: float) -> bool:
        """Tells whether a line had no space for the first word of the next one."""
        # Behind a hyphen, there is no gap.
        gap = 0 if before.text.endswith("-") else _measure_gap(before, after)
        return self._needs_more(before, after.search(FIRST_WORD), width, gap)

    def are_broken(self, lines: Lines, width: float) -> bool:
        """Tells whether all lines are one long word, because each one had no space for the next letter."""
        letters = [line.search(FIRST_LETTER) for line in lines[1:]]
        pairs = zip(lines, letters, strict=False)
        return all(self._needs_more(*pair, width) for pair in pairs)

    def _needs_more(self, before: Text, addition: Text | None, width: float, gap: float = 0) -> bool:
        if addition is None:
            return False
        needed = _measure(before) + gap + _measure(addition)
        return needed > (width - TOLERANCE) * self.unit


def find_header(page: Text) -> Text | None:
    """Finds the line with the headers of the table."""
    return next(filter(_is_header, page.lines), None)


def find_frame(header: Text) -> Frame | None:
    """Measures the content by the headers of the table, which start and end near its edges."""
    unit = header.size / USUAL_SIZE
    frame = Frame(header.left - INDENT * unit, unit)
    is_clear = frame.are_texts(header.cells, USUAL_SIZE)
    return frame if is_clear and frame.ends_at(header, INDENT) else None


def _is_header(line: Text) -> bool:
    cells = line.cells
    if len(cells) != HEADER_CELLS:
        return False
    description, amount = cells
    return DESCRIPTION.is_known(description.text) and AMOUNT.is_known(amount.text)


def _measure_gap(*lines: Text) -> float:
    """Measures the usual gap between two words in the first line that has some."""
    for line in lines:
        words = _list_words(line)
        if len(words) > 1:
            space = _measure(line) - sum(map(_measure, words))
            return space / (len(words) - 1)
    return WORD_GAP * lines[0].size


def _list_words(line: Text) -> list[Text]:
    words = []
    rest = line
    word = rest.search(r"^\S+")
    while word:
        words.append(word)
        rest = rest.leave_out(word)
        word = rest.search(r"^\S+")
    return words


def _measure(text: Text) -> float:
    return text.right - text.left
