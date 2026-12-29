"""Finds the rows of labels above the table. Each of the four columns has a label, and its value below it."""

from dataclasses import dataclass
from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.linkedin.v0001.frame import (
    COLUMN_GAP,
    SAME_EDGE,
    SAME_HEIGHT,
    is_below,
    is_near,
    is_text,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Label, Text

    Lines = Sequence[Text]
    Found = tuple[Label, Text, Text]

COLUMN_LEFTS = (21, 163.875, 306.75, 449.625)
# The width of the text in a column. The next column starts only 1.5 points behind it.
COLUMN_WIDTH = 141.4
# From the top of a label to the top of its value.
VALUE_DISTANCE = 17.6


@dataclass(frozen=True, slots=True)
class Cell:
    """A label and the lines below it."""

    label: Label
    wording: Text
    lines: Lines
    # The right edge of the column.
    right: float

    @property
    def has_value(self) -> bool:
        """Tells whether the lines stand where a value has to be, and do not run into the next column.

        A full line comes near to the next column, but then another line follows. So the last one must have some space,
        or nothing would tell whether it ends there.
        """
        left = self.wording.left
        are_texts = [is_text(line, left) for line in self.lines]
        if not self.lines or not all(are_texts):
            return False
        is_last_column = left > COLUMN_LEFTS[2] + COLUMN_WIDTH
        has_space = self.lines[-1].right <= self.right - COLUMN_GAP
        if not has_space and not is_last_column:
            return False
        return is_below(self.wording, self.lines[0], VALUE_DISTANCE)

    @property
    def last_top(self) -> float:
        """The top of the last line."""
        last = self.lines[-1] if self.lines else self.wording
        return last.top


def find_top(region: Text, wanted: Sequence[Label]) -> float | None:
    """Finds the top of a row by the labels that it can have, one for each column."""
    tops = [wording.top for _, wording, _ in _find_wordings(region, wanted)]
    return min(tops, default=None)


def find_cells(region: Text, wanted: Sequence[Label]) -> list[Cell]:
    """Finds the labels of one row, and the lines below them to the end of the region."""
    top = find_top(region, wanted)
    cells = []
    for label, wording, column in _find_wordings(region, wanted):
        if top is not None and is_near(wording.top, top, SAME_HEIGHT):
            lines = column.within(top=wording.bottom).lines
            cells.append(Cell(label, wording, lines, wording.left + COLUMN_WIDTH))
    return cells


def ends_above(cells: Sequence[Cell], top: float) -> bool:
    """Tells whether the last line of a row is where the place of the next row says.

    If a text stands below a value, the next row is lower; if it is not, the text is a stray one.
    """
    last = max(cell.last_top for cell in cells)
    return is_near(last, top, SAME_HEIGHT)


def _find_wordings(region: Text, wanted: Sequence[Label]) -> list[Found]:
    """Finds each label with its wording and its column."""
    found = []
    columns = _split_columns(region)
    for label, left, column in zip(wanted, COLUMN_LEFTS, columns, strict=False):
        texts = (line for line in column.lines if label.is_known(line.text))
        wording = next(texts, None)
        if wording and is_text(wording, left):
            found.append((label, wording, column))
    return found


def _split_columns(region: Text) -> list[Text]:
    """Splits a region where the columns start. A text that crosses such an edge does not start there, so it is left."""
    edges = [left - SAME_EDGE for left in COLUMN_LEFTS]
    sides = pairwise((*edges, inf))
    return [region.within(left=left, right=right) for left, right in sides]
