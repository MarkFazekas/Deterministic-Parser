"""Knows the places of the layout, in points, and tells whether a text stands at one of them."""

from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text

# The sizes of the title, of the head and of everything else.
TITLE = 14
HEAD = 10
TABLE = 8
SAME_SIZE = 0.1

LEFT = 7.2
VALUE_LEFT = 208.8
RIGHT_COLUMN = 280.8
CODE_LEFT = 482.4
# The amounts end here. The corner of each page and the grand total end up to 0.6 farther to the right.
RIGHT = 554.4
CORNER_RIGHT = 554.7

# From the top of a line to that of the next one. The browser moves each line to a whole pixel.
HEAD_LINE = 12
ROW = 14
WRAPPED_ROW = 10.1
SAME_DISTANCE = 1.1
# The originals stand up to 0.7 lower than the samples.
SAME_TOP = 1.2
SAME_EDGE = 0.8
# The space of the font, in units of its size.
SPACE = 0.278


class Column(NamedTuple):
    """The edge at which the texts of a column are aligned."""

    edge: float
    is_right: bool = False

    def has(self, text: Text) -> bool:
        """Tells whether a text is aligned at this edge."""
        return is_near(text.right if self.is_right else text.left, self.edge)

    def cut(self, text: Text) -> Sequence[Text]:
        """Cuts a text at this edge if there is a gap as between two columns, or returns all of it."""
        if not text.left + SAME_EDGE < self.edge < text.right - SAME_EDGE:
            return (text,)
        cut = text.cut_after if self.is_right else text.cut_before
        parts = cut(self.edge)
        return parts if all(parts) else (text,)


type Columns = Mapping[str, Column]
type Cells = Mapping[str, Text]


def make_columns(left: Mapping[str, float], right: Mapping[str, float]) -> Columns:
    """Makes the columns of a table from the left edges of the texts and the right edges of the numbers."""
    columns = {name: Column(edge) for name, edge in left.items()}
    for name, edge in right.items():
        columns[name] = Column(edge, is_right=True)
    return MappingProxyType(columns)


def is_near(edge: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two edges are at the same place."""
    return abs(edge - other) <= tolerance


def is_text(text: Text, size: float) -> bool:
    """Tells whether this is one text of a size."""
    return bool(text) and text.is_single and is_near(text.size, size, SAME_SIZE)


def starts_at(text: Text, left: float, size: float) -> bool:
    """Tells whether this is one text of a size with its left edge at a place."""
    return is_text(text, size) and is_near(text.left, left)


def follows(before: Text, after: Text, distance: float, tolerance: float = SAME_DISTANCE) -> bool:
    """Tells whether the second line stands below the first one at a distance, from top to top, on the same page."""
    is_below = is_near(after.top, before.top + distance, tolerance)
    return before.page == after.page and is_below


def take_run(lines: Sequence[Text], distance: float) -> Sequence[Text]:
    """Takes the lines from the first one on that follow each other at a distance."""
    count = 1
    for before, after in pairwise(lines):
        if not follows(before, after, distance):
            break
        count += 1
    return lines[:count]


def is_run(lines: Sequence[Text], distance: float) -> bool:
    """Tells whether all lines follow each other at a distance."""
    return len(take_run(lines, distance)) == len(lines)


def can_go_on(before: Text, after: Text, width: float) -> bool:
    """Tells whether a line can be the rest of the one above it, in a text that has a width.

    It cannot if its first word, or the part of it before a hyphen, had space there.
    """
    start = after.search(r"^[^\s-]+-?") or after
    space = SPACE * before.size
    return _measure(before) + space + _measure(start) > width


def is_wrapped(lines: Sequence[Text], width: float) -> bool:
    """Tells whether each line can be the rest of the one above it."""
    return all(can_go_on(*pair, width) for pair in pairwise(lines))


def split_row(line: Text, columns: Columns, size: float = TABLE) -> Cells:
    """Splits a line into the cells of a table, or returns nothing if a text is in no column or two are in one.

    Two texts can be so near that they look like one. They are taken apart only at the edge of a column.
    """
    cells: dict[str, Text] = {}
    for part in _cut_all(line, columns):
        name = _find_name(part, columns)
        if name is None or name in cells or not is_text(part, size):
            return {}
        cells[name] = part
    return cells


def _find_name(part: Text, columns: Columns) -> str | None:
    """Finds the only column in which a text is aligned."""
    names = [name for name in columns if columns[name].has(part)]
    return names[0] if len(names) == 1 else None


def _cut_all(line: Text, columns: Columns) -> Iterator[Text]:
    parts: Sequence[Text] = line.cells
    for column in columns.values():
        parts = [piece for part in parts for piece in column.cut(part)]
    yield from parts


def _measure(text: Text) -> float:
    return text.right - text.left
