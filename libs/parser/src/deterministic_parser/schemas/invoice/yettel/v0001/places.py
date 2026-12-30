"""Knows the places of the layout, in points, and splits its rows into columns."""

from itertools import chain, pairwise
from math import inf
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text

    Cells = Mapping[str, Text]
    # Where the next column can begin, and the edge at which the texts of this one are aligned, by its name.
    Edges = Mapping[str, tuple[float, float]]

# The left edges of the first page, and of the top of the others.
LEFT = 49.5
VALUE_LEFT = 201.3
RIGHT_PART = 362.7
RIGHT_VALUE = 493.2
# Those of the appendix.
HEADING = 28.5
TABLE = 39.6
# The sizes tell the parts of the layout apart.
LARGE = 12
USUAL = 9
SUBHEADING = 8
SMALL = 7
TINY = 6
SAME_SIZE = 0.1
# An edge moves a little between bold and light letters, and between one digit and two.
SAME_EDGE = 1
# In units of the font size, from the top of a line to that of the next one.
NEXT_LINE = 1.7
SAME_LINE = 0.8


class Column(NamedTuple):
    """A column of a table: where the next one can begin, and the edge at which its texts are aligned."""

    name: str
    end: float
    left: float | None = None
    right: float | None = None

    def move(self, left: float) -> Column:
        """Makes the same column with its texts at another left edge."""
        return self._replace(left=left)

    def fits(self, cell: Text) -> bool:
        """Tells whether a text is one that stands at its edge."""
        if self.left is None:
            return ends_at(cell, self.right or 0)
        return starts_at(cell, self.left)


def make_columns(starting: Edges, ending: Edges) -> tuple[Column, ...]:
    """Makes the columns of a table from left to right: those aligned at their left edge, and at their right one."""
    left = map(_start, starting.items())
    right = map(_end, ending.items())
    columns = sorted(chain(left, right), key=lambda column: column.end)
    return tuple(columns)


def _start(entry: tuple[str, tuple[float, float]]) -> Column:
    name, (end, left) = entry
    return Column(name, end, left=left)


def _end(entry: tuple[str, tuple[float, float]]) -> Column:
    name, (end, right) = entry
    return Column(name, end, right=right)


def is_text(text: Text, size: float) -> bool:
    """Tells whether this is one text of a size."""
    return _is_single(text) and abs(text.size - size) <= SAME_SIZE


def starts_at(text: Text, left: float) -> bool:
    """Tells whether this is one text with its left edge at a place."""
    return _is_single(text) and abs(text.left - left) <= SAME_EDGE


def ends_at(text: Text, right: float) -> bool:
    """Tells whether this is one text with its right edge at a place."""
    return _is_single(text) and abs(text.right - right) <= SAME_EDGE


def split_row(line: Text, columns: Sequence[Column]) -> Cells | None:
    """Splits a row into the texts of its columns, or returns nothing if one of them is not at its edge.

    A text that reaches into the next column is cut, and then its second part is not at the edge of that column.
    """
    cells = {}
    start = -inf
    for column in columns:
        cell = line.within(left=start, right=column.end)
        start = column.end
        if cell and not column.fits(cell):
            return None
        cells[column.name] = cell
    return cells


def are_even(lines: Sequence[Text]) -> bool:
    """Tells whether lines follow each other at the usual distance."""
    return all(SAME_LINE < distance <= NEXT_LINE for distance in _measure(lines))


def _measure(lines: Sequence[Text]) -> Iterator[float]:
    """Measures the distances between lines, in units of the font size."""
    for before, after in pairwise(lines):
        yield (after.top - before.top) / after.size


def _is_single(text: Text) -> bool:
    return bool(text) and text.is_single
