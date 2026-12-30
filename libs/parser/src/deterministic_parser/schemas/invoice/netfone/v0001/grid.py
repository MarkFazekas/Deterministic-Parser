"""Finds the columns of the table by the line with their headers.

The width of the columns depends on what is in them, but every header stands in the middle of its column. So the edge of
the table and the headers tell all borders, and the borders that are counted from the left edge have to meet those that
are counted from the right one. No other layout does this, so it also recognises the documents in any language.
"""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.frame import TABLE, cut, find_middle, is_near, is_text

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

TABLE_LEFT = 35.4
TABLE_RIGHT = 559.9
COLUMN_COUNT = 7
# The columns whose right borders are counted from the left edge.
LEFT_COLUMNS = 3
# How exactly the borders meet.
SAME_BORDER = 1
# Between the border of a column and the text in it.
PADDING = 2.85
NARROWEST = 20


class Grid(NamedTuple):
    """The borders between the columns: rate, quantity, unit price, net, VAT and gross amount."""

    borders: Sequence[float]

    @property
    def name_right(self) -> float:
        """The edge up to which a description goes."""
        return self.borders[0] - PADDING

    @property
    def edges(self) -> Sequence[float]:
        """Where the values stand: the middle of the rate, the left edge of the quantity and the right ones of the others."""
        rate, quantity, _, *others = self.borders
        rights = (border - PADDING for border in (*others, TABLE_RIGHT))
        return ((rate + quantity) / 2, quantity + PADDING, *rights)

    def split(self, line: Text) -> Sequence[Text] | None:
        """Splits a line into its seven columns, unless a text goes over a border."""
        return cut(line, self.borders)

    def split_sums(self, line: Text) -> Sequence[Text] | None:
        """Splits a line into a name of any length and the three amounts behind it."""
        return cut(line, self.borders[-LEFT_COLUMNS:])


def find_grid(header: Text) -> Grid | None:
    """Finds the borders, if this line has the headers of the table."""
    cells = header.cells
    if len(cells) != COLUMN_COUNT:
        return None
    middles = list(map(find_middle, cells))
    from_left = _list_borders(TABLE_LEFT, middles[:LEFT_COLUMNS])
    from_right = _list_borders(TABLE_RIGHT, reversed(middles[LEFT_COLUMNS:]))
    borders = (*from_left[:-1], *reversed(from_right))
    is_met = is_near(from_left[-1], from_right[-1], SAME_BORDER)
    are_texts = all(map(is_text, cells))
    return Grid(borders) if is_met and are_texts and _are_wide(borders) else None


def _are_wide(borders: Sequence[float]) -> bool:
    edges = (TABLE_LEFT, *borders, TABLE_RIGHT)
    widths = [right - left for left, right in pairwise(edges)]
    return min(widths) > NARROWEST


def _list_borders(edge: float, middles: Iterable[float]) -> Sequence[float]:
    borders = [edge]
    for middle in middles:
        borders.append(2 * middle - borders[-1])
    return borders[1:]


def find_header(lines: Iterable[Text]) -> tuple[Text, Grid] | None:
    """Finds the line with the headers and its columns."""
    for line in lines:
        # Most lines have another size or are not that wide, and this is quicker.
        grid = find_grid(line) if is_near(line.size, TABLE, 1) else None
        if grid:
            return line, grid
    return None
