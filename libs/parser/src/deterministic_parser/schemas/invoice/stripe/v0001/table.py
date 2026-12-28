"""Splits the rows of the table, whose numbers are aligned to the right or, in some documents, to the left."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.stripe.v0001.amounts import MONEY
from deterministic_parser.schemas.invoice.stripe.v0001.frame import MARK

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.stripe.v0001.header import Header

    Cells = dict[str, Text]

LAST_AMOUNT = rf"(?<!\S){MONEY}$"
MARK_TEXT = re.compile(r"\[(?P<number>[1-9][0-9]?)\]")
# In units of the usual font size.
# From the top of a mark such as "[1]" down to that of the tax rate that it belongs to.
MARK_DISTANCES = (0.1, 0.4)
NARROWEST_GAP = 0.5
# Every item has the other numbers, but a credit has no unit price.
OPTIONAL_NUMBERS = frozenset(("unit_price",))


class Row(NamedTuple):
    """The cells of a line of the table. A part is empty where the line has nothing."""

    description: Text
    numbers: Cells
    mark: Text | None
    has_all_numbers: bool


type Rows = dict[Text, Row]


class Table:
    """The places of the columns, and the marks behind the tax rates."""

    def __init__(self, frame: Frame, header: Header, marks: Sequence[Text]) -> None:
        """Takes the header with the labels."""
        self.frame = frame
        self._cells = header.cells
        self._marks = marks
        self._gap = frame.scale(NARROWEST_GAP)

    def split_lines(self, lines: Sequence[Text]) -> Rows:
        """Splits the lines in the way that fits more of them. A line with a text at no place of the table is left out."""
        right: Rows = {}
        left: Rows = {}
        for line in lines:
            mark = self._find_mark(line)
            self._add_row(right, line, mark, self._cut_right(line, mark))
            self._add_row(left, line, mark, self._cut_left(line))
        return max(right, left, key=_count_cells)

    def _add_row(self, rows: Rows, line: Text, mark: Text | None, numbers: Cells) -> None:
        row = self._make_row(line, mark, numbers)
        if row:
            rows[line] = row

    def _make_row(self, line: Text, mark: Text | None, numbers: Cells) -> Row | None:
        """Makes a row, if each part of the line is a single text at the place of its column."""
        ends = [number.left for number in numbers.values()]
        end = min(ends, default=self.frame.right + self.frame.unit)
        description = line.within(right=end)
        if description and not self._is_between(description, self.frame.left, end):
            return None
        parts = [part for part in (description, *numbers.values()) if part]
        used = sum(len(part.indexes) for part in parts)
        are_single = all(map(self.frame.is_single, parts))
        if used != len(line.indexes) or not are_single:
            return None
        missing = self._cells.keys() - numbers.keys()
        return Row(description, numbers, mark, missing <= OPTIONAL_NUMBERS)

    def _is_between(self, text: Text, start: float, end: float) -> bool:
        return self.frame.is_text_between(text, start, end - self._gap)

    def _ends_right(self, line: Text) -> bool:
        return self.frame.is_same(line.right, self.frame.right)

    def _find_mark(self, line: Text) -> Text | None:
        """Finds the mark that stands a little higher, right behind a cell of the line."""
        nearest, furthest = MARK_DISTANCES
        near = []
        for mark in self._marks:
            distance = self.frame.measure(mark, line)
            if mark.page == line.page and nearest <= distance <= furthest:
                near.append(mark)
        return near[0] if len(near) == 1 else None

    def _cut_right(self, line: Text, mark: Text | None) -> Cells:
        """Finds the cells that end where the label of their column ends. A mark is a part of the tax rate."""
        found = {}
        for cell in line.cells:
            if mark and self.frame.is_same(cell.right, mark.left):
                found.update(self._find_columns(cell, mark.right, ("tax_rate",)))
            else:
                found.update(self._find_columns(cell, cell.right, self._cells))
        return found

    def _find_columns(self, cell: Text, end: float, names: Iterable[str]) -> Cells:
        found = {}
        for name in self._cells.keys() & names:
            if self.frame.is_same(end, self._cells[name].right):
                found[name] = cell
        return found

    def _cut_left(self, line: Text) -> Cells:
        """Cuts the line where the label of each column starts; the amount is at the right edge here too."""
        amount = line.search(LAST_AMOUNT)
        if amount is None or not self._ends_right(line):
            return {}
        found = {"amount": amount}
        end = amount.left
        *others, _ = self._cells.items()
        for name, label in reversed(others):
            shift = self._gap / 2
            start = label.left
            part = line.within(left=start - shift)
            part = part.within(right=end - shift)
            if part and self._is_between(part, start, end):
                found[name] = part
            end = start
        return found


def find_marks(frame: Frame, lines: Iterable[Text]) -> list[Text]:
    """Finds the small numbers in brackets above the line of the tax rates."""
    marks = [line for line in lines if MARK_TEXT.fullmatch(line.text)]
    return [mark for mark in marks if frame.has_size(mark, MARK)]


def parse_mark(text: str) -> int | None:
    """Understands a mark such as `[1]`."""
    match = MARK_TEXT.fullmatch(text)
    return int(match["number"]) if match else None


def _count_cells(rows: Rows) -> int:
    counts = [len(row.numbers) for row in rows.values()]
    return sum(counts) + len(counts)
