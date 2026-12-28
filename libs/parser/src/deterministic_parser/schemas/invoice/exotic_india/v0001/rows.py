"""Puts the lines of each row together: an item, the adjustment or the total. Only their places count here."""

from dataclasses import dataclass, field
from math import inf
from operator import attrgetter
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.exotic_india.v0001.amounts import LAST_AMOUNT
from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import ROW_SIZE, SMALL_SIZE, is_wrapped

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import Frame

# From the top of one line to the top of the next.
HEADING_TO_ROW = 39.1
ITEM_TO_ROW = 51.2
TOTAL_TO_TOTAL = 22.5
NAME_LINE = 15
NAME_TO_DETAILS = 17.8
DETAILS_LINE = 12
# The column of the names, which is narrower if an amount needs more space.
NAME_WIDTH = 286
AMOUNT_GAP = 10


@dataclass(slots=True, eq=False)
class Row:
    """The lines of a row."""

    names: list[Text]
    amount: Text
    # The small lines below the name, the last of which has the quantity. Only an item has them.
    details: list[Text] = field(default_factory=list)

    @property
    def last_line(self) -> Text:
        """The last line that belongs to the row."""
        return (*self.names, *self.details)[-1]


class Rows(NamedTuple):
    """The items, and the rows below them, the last of which is the total."""

    items: Sequence[Row]
    totals: Sequence[Row]


def find_rows(frame: Frame, heading: Text, lines: Sequence[Text]) -> Rows:
    """Finds the rows. A line that is not at its place is in none of them, and neither is a row without its end."""
    firsts = [_split_first_line(frame, line) for line in lines]
    width = _measure_names(frame, [first.amount for first in firsts if first])
    rows: list[Row] = []
    for line, first in zip(lines, firsts, strict=True):
        if first is None:
            _add_line(frame, rows, line, width)
        elif _starts_row(frame, rows, heading, line):
            rows.append(first)
    return _split_rows(rows)


def _split_rows(rows: Sequence[Row]) -> Rows:
    """Splits the rows below the last item. A row without small lines above it is left out."""
    items = tuple(filter(attrgetter("details"), rows))
    below: list[Row] = []
    for row in rows:
        below.append(row)
        if row.details:
            below.clear()
    totals = [total for total in below if len(total.names) == 1]
    return Rows(items, totals)


def _split_first_line(frame: Frame, line: Text) -> Row | None:
    """Splits the first line of a row into the name and the amount at the right edge."""
    last = line.cells[-1]
    if last == line:
        # A long name can nearly touch a long amount.
        last = line.search(LAST_AMOUNT) or line
    parts = line.cut_before(last.left)
    usual = [part for part in parts if part and frame.is_single(part, ROW_SIZE)]
    if len(usual) != len(parts):
        return None
    name, amount = parts
    if frame.is_left(name) and frame.is_same(amount.right, frame.right):
        return Row([name], amount)
    return None


def _measure_names(frame: Frame, amounts: Sequence[Text]) -> float:
    """Measures the column of the names, which ends before the longest amount."""
    lefts = [amount.left - frame.left for amount in amounts]
    space = min(lefts, default=inf) / frame.unit
    return min(NAME_WIDTH, space - AMOUNT_GAP)


def _starts_row(frame: Frame, rows: Sequence[Row], heading: Text, line: Text) -> bool:
    """Tells whether a line is at the place of the next row."""
    if rows:
        before = rows[-1].last_line
        distance = ITEM_TO_ROW if rows[-1].details else TOTAL_TO_TOTAL
    else:
        before = heading
        distance = HEADING_TO_ROW
    return frame.starts_page(before, line) or frame.is_at(before, line, distance)


def _add_line(frame: Frame, rows: Sequence[Row], line: Text, width: float) -> None:
    """Adds a line to the name or to the details of the last row, if it is at the place of the next one."""
    if not rows or not _is_in_names(frame, line, width):
        return
    row = rows[-1]
    if frame.is_single(line, SMALL_SIZE):
        distance = DETAILS_LINE if row.details else NAME_TO_DETAILS
        if frame.continues(row.last_line, line, distance):
            row.details.append(line)
    elif frame.is_single(line, ROW_SIZE) and _continues_name(frame, row, line, width):
        row.names.append(line)


def _is_in_names(frame: Frame, line: Text, width: float) -> bool:
    """Tells whether a line lies in the column of the names."""
    longest = (width + 1) * frame.unit
    return frame.is_left(line) and line.right - frame.left <= longest


def _continues_name(frame: Frame, row: Row, line: Text, width: float) -> bool:
    before = row.last_line
    is_next = not row.details and frame.continues(before, line, NAME_LINE)
    return is_next and is_wrapped(frame, before, line, width)
