"""Finds the rows of the table: headings, items with their descriptions, and subtotals.

The left edge of a row tells its level, and the distance to the row above it tells whether both belong to the table.
"""

from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.frame import (
    can_go_on,
    ends_column,
    follows,
    is_centered,
    is_near,
    is_text,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.netfone.v0001.grid import Grid
    from deterministic_parser.schemas.invoice.netfone.v0001.sheet import Header

HEADER = "header"
CONTRACT = "contract"
PHONE = "phone"
GROUP = "group"
# A row of the contract itself, which stands where a group does.
CONTRACT_ITEM = "item of a contract"
ITEM = "item"
PHONE_SUM = "sum of a phone"
CONTRACT_SUM = "sum of a contract"
# These three are the start of the summary.
ROUNDING = "rounding"
TOTAL = "total"

# The left edges of the levels: the contract, the phone number, the group and the item.
LEVELS = (38.2, 49.45, 63.65, 77.85)
HEADINGS = (CONTRACT, PHONE, GROUP)
ITEMS = MappingProxyType({0: ROUNDING, 2: CONTRACT_ITEM, 3: ITEM})
SUMS = (CONTRACT_SUM, PHONE_SUM)
LINE = 9
# From the header of the table to the first row on its page, which can be any.
FIRST_ROW = 15.7
FIRST_ROW_TOLERANCE = 2.5
# From the top of a line to the top of the next one. Nothing else follows each other.
DISTANCES: Mapping[tuple[str, str], float] = MappingProxyType(
    {
        (CONTRACT, PHONE): 14.7,
        (CONTRACT, CONTRACT_ITEM): 11.95,
        (PHONE, GROUP): 14.7,
        (GROUP, ITEM): LINE,
        (ITEM, ITEM): LINE,
        (ITEM, GROUP): 11.7,
        (ITEM, PHONE_SUM): 11.7,
        (CONTRACT_ITEM, CONTRACT_ITEM): LINE,
        (CONTRACT_ITEM, PHONE): 11.9,
        (CONTRACT_ITEM, CONTRACT_SUM): 11.8,
        (PHONE_SUM, PHONE): 14.8,
        (PHONE_SUM, CONTRACT_SUM): 15.3,
        (CONTRACT_SUM, CONTRACT): 18.2,
        (CONTRACT_SUM, ROUNDING): 15.3,
        (CONTRACT_SUM, TOTAL): 17.3,
        (ROUNDING, TOTAL): 11.6,
    }
)


class Row(NamedTuple):
    """The first line of a row, and what stands in its columns."""

    kind: str
    # All lines of the text in the first column.
    names: Sequence[Text]
    # The rate, the quantity, the unit price and the three amounts of an item, or only the amounts of a subtotal.
    cells: Sequence[Text] = ()

    @property
    def name(self) -> Text:
        """The first line in the first column."""
        return self.names[0]

    def add_line(self, line: Text) -> Row:
        """Adds a line to the text in the first column."""
        return self._replace(names=(*self.names, line))

    @property
    def is_summary(self) -> bool:
        """Tells whether this is the start of the summary."""
        return self.kind in {ROUNDING, TOTAL}


def find_rows(header: Header, lines: Sequence[Text]) -> Sequence[Row | None]:
    """Finds the rows of a page up to the totals. A line that does not stand at the place of the next one is nothing."""
    rows: list[Row | None] = []
    above = header.last
    for line in lines:
        row = rows[-1] if rows else Row(HEADER, (above,))
        if row and _is_description(row, line, header.grid):
            rows[-1] = row.add_line(line)
        else:
            rows.append(_find_next(row, above, line, header.grid))
        above = line
    found = [row.kind if row else "" for row in rows]
    if TOTAL not in found:
        return rows
    return rows[: found.index(TOTAL) + 1]


def _find_next(last: Row | None, above: Text, line: Text, grid: Grid) -> Row | None:
    row = _find_row(line, grid)
    # Below a line that is not understood the distance says nothing, and the document is incomplete anyway.
    if row is None or last is None:
        return row
    return row if _is_next(last.kind, row.kind, above, line) else None


def _is_description(row: Row, line: Text, grid: Grid) -> bool:
    """Tells whether a line is the rest of the description of an item."""
    above = row.names[-1]
    is_item = row.kind in {ITEM, CONTRACT_ITEM}
    if not is_item or not follows(above, line, LINE):
        return False
    is_inside = line.right <= grid.name_right + 1
    if not is_inside or not starts_at(line, above.left):
        return False
    return can_go_on(above, line, grid.name_right - above.left)


def _is_next(kind: str, next_kind: str, last: Text, line: Text) -> bool:
    if kind == HEADER:
        return is_near(line.top - last.top, FIRST_ROW, FIRST_ROW_TOLERANCE)
    distance = DISTANCES.get((kind, next_kind))
    return distance is not None and follows(last, line, distance)


def _find_row(line: Text, grid: Grid) -> Row | None:
    """Finds out which row a line is, by the level of its first text and by the columns that have a value."""
    left = min(LEVELS, key=partial(_measure_gap, line))
    if not is_near(line.left, left):
        return None
    level = LEVELS.index(left)
    if is_text(line):
        kinds = HEADINGS[level : level + 1]
        return Row(kinds[0], (line,)) if kinds else None
    return _find_item(line, grid, level) or _find_sums(line, grid, level)


def _measure_gap(line: Text, left: float) -> float:
    return abs(line.left - left)


def _find_item(line: Text, grid: Grid, level: int) -> Row | None:
    name, *cells = grid.split(line) or (None,)
    if name is None or level not in ITEMS or not all(cells):
        return None
    rate, quantity, *amounts = cells
    middle, left, *rights = grid.edges
    is_placed = is_centered(rate, middle) and starts_at(quantity, left)
    if not is_placed or not is_text(name):
        return None
    are_placed = all(map(ends_column, amounts, rights, strict=True))
    return Row(ITEMS[level], (name,), cells) if are_placed else None


def _find_sums(line: Text, grid: Grid, level: int) -> Row | None:
    """Finds a subtotal, whose name repeats a number, or the total, whose name has none."""
    if level >= len(SUMS):
        return None
    name, *amounts = grid.split_sums(line) or (None,)
    if name is None or not is_text(name):
        return None
    rights = grid.edges[-len(amounts) :]
    if not all(map(ends_column, amounts, rights, strict=True)):
        return None
    has_number = name.search("[0-9]") is not None
    kind = TOTAL if level == 0 and not has_number else SUMS[level]
    return Row(kind, (name,), amounts)
