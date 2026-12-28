"""Knows the places of the columns, and what belongs together in one of them."""

from dataclasses import dataclass
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.spacing import drop_crowded

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.text_flow import TextFlow

# All lengths are in units of the usual font size.
TOLERANCE = 0.12
# The columns, by the distance from their left edge to the right edge of the page's content.
MARGIN = 62.55
DATE = 62.18
DESCRIPTION = 48.56
DESCRIPTION_END = 13.5
ACCOUNT_LABEL = 24.56
ACCOUNT_VALUE = 16.51
# From the top of one line to the top of the next; the lines of one text are up to 1.8 apart.
LINE_DISTANCE = 2
# A narrow gap between two words.
WORD_GAP = 0.2
# Headings and small lines differ from the usual font size by more than this factor.
OTHER_SIZE = 1.2


@dataclass(frozen=True, slots=True)
class Frame:
    """The columns of a page, which are measured from the right edge of its content."""

    right: float
    # The usual font size.
    unit: float
    # Where the text of each page can go on.
    flow: TextFlow

    def place(self, column: float) -> float:
        """Returns the left edge of a column."""
        return self.right - column * self.unit

    def is_same(self, edge: float, other: float) -> bool:
        """Tells whether two edges are at the same place."""
        return abs(edge - other) <= TOLERANCE * self.unit

    def is_in(self, text: Text, column: float) -> bool:
        """Tells whether a text starts at the left edge of a column."""
        return self.is_same(text.left, self.place(column))

    def take(self, lines: Iterable[Text], column: float, end: float) -> list[Text]:
        """Takes the lines that start at the left edge of a column. Those that run into each other are left out."""
        parts = self._list_parts(lines, column, end)
        return drop_crowded([part for part in parts if self.is_in(part, column)])

    def take_amounts(self, lines: Iterable[Text], column: float) -> list[Text]:
        """Takes the lines of the last column, which end at its right edge."""
        parts = self._list_parts(lines, column, 0)
        aligned = [part for part in parts if self.is_same(part.right, self.right)]
        return drop_crowded(aligned)

    def split(self, line: Text, edge: float) -> tuple[Text, Text]:
        """Cuts a line at the left edge of a column. Either part may be empty."""
        cut = edge - TOLERANCE * self.unit
        return line.within(right=cut), line.within(left=cut)

    def is_usual(self, line: Text) -> bool:
        """Tells whether a text has the usual font size."""
        return not self.is_small(line) and not self.is_large(line)

    def is_large(self, line: Text) -> bool:
        """Tells whether a text has the font size of a heading or a name."""
        return line.size > OTHER_SIZE * self.unit

    def is_small(self, line: Text) -> bool:
        """Tells whether a text is smaller than usual."""
        return line.size * OTHER_SIZE < self.unit

    def _list_parts(self, lines: Iterable[Text], column: float, end: float) -> list[Text]:
        """Lists the lines in a column. Those with two texts are left out."""
        left, right = self.place(column), self.place(end)
        found = [line.take_column_lines(left=left, right=right) for line in lines]
        return [part for parts in found for part in parts]


def claim_label(document: Document, text: Text, label: Label) -> bool:
    """Claims a label by its place. An unknown wording with digits is more than a label, so it stays a leftover."""
    if text.search("[0-9]"):
        return document.label(text, label)
    return document.label_by_place(text, label)


def is_near(frame: Frame, before: Text, after: Text, distance: float = LINE_DISTANCE) -> bool:
    """Tells whether a line follows another one. A text may go on at the top of the next page if its own is full."""
    size = max(before.size, after.size)
    if after.page != before.page:
        return frame.flow.goes_on(before, after, distance * size)
    return after.top - before.top <= distance * size


def is_wrapped(frame: Frame, before: Text, after: Text, end: float) -> bool:
    """Tells whether a line can only be the rest of the one above it, whose end had no space for the next word."""
    word = after.search(r"^\S+")
    if word is None or not is_near(frame, before, after):
        return False
    start = before.right + WORD_GAP * before.size
    return start + word.right - word.left > end


def take_run(frame: Frame, lines: Sequence[Text]) -> list[Text]:
    """Takes the lines from the first one until the first large gap."""
    run = list(lines[:1])
    for before, after in pairwise(lines):
        if not is_near(frame, before, after):
            break
        run.append(after)
    return run
