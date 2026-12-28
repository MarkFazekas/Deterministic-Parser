"""Finds the rows of the totals, whose labels and amounts stand at the right edge of the table."""

from dataclasses import replace
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.hotmart.v0001.frame import TABLE_SIZE
from deterministic_parser.schemas.invoice.hotmart.v0001.table import (
    AMOUNT_COLUMN,
    ITEM_TO_ITEM,
    TABLE_LINE,
    is_amount,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance, Frame

ROW_COUNT = 4
# As a part of the font size.
EURO_WIDTH = 0.556
TABLE_TO_TOTALS: Distance = (34, 38.5)
LABEL_END = 449.6


class Row(NamedTuple):
    """A label, and the lines of the amount beside it."""

    label: Text
    lines: list[Text]


def find_start(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the first line that has only a label and an amount at the right edges."""
    for place, line in enumerate(lines):
        if _find_row(frame, line):
            return place
    message = "The totals are missing"
    raise SchemaError(message)


def measure_euro(frame: Frame, lines: Sequence[Text]) -> Frame:
    """Finds out by the last amount, the total, whether the file states the width of the sign of the euro.

    It is decided once, because with both answers a digit behind an amount could be taken for a part of it.
    """
    frames = (frame, replace(frame, missing_width=EURO_WIDTH))
    for line in reversed(lines):
        fitting = [each for each in frames if _find_row(each, line)]
        if fitting:
            return fitting[0]
    return frame


def find_total_rows(frame: Frame, above: Text, lines: Sequence[Text]) -> list[Row]:
    """Finds the rows from the first line on, until a line is not where the next one must be."""
    rows: list[Row] = []
    for line in lines:
        if not _add_line(frame, rows, above, line):
            break
        above = line
    return rows


def _find_row(frame: Frame, line: Text) -> Row | None:
    edge = frame.place(AMOUNT_COLUMN.start)
    label = line.within(right=edge)
    amount = line.within(left=edge)
    if not label or not amount or not is_amount(frame, amount):
        return None
    is_even = label.is_single and frame.has_size(label, TABLE_SIZE)
    # The end of a long number of an item can stand at the same place, but it has no letters.
    has_letters = label.search(r"[^\W\d_]{2}") is not None
    is_label = has_letters and frame.is_at(label.right, LABEL_END)
    return Row(label, [amount]) if is_even and is_label else None


def _add_line(frame: Frame, rows: list[Row], above: Text, line: Text) -> bool:
    """Adds a line as the next row, or to a long amount above it, and tells whether it is one of them."""
    row = _find_row(frame, line)
    if row and len(rows) < ROW_COUNT:
        distance = ITEM_TO_ITEM if rows else TABLE_TO_TOTALS
        # The rows have known labels, so they can start a page whose predecessor is not full.
        is_first = frame.is_at_the_top(above, line)
        is_next = is_first or frame.is_below(above, line, distance)
        rows.extend([row] if is_next else [])
        return is_next
    is_rest = bool(rows) and is_amount(frame, line)
    if not is_rest or not frame.is_below(above, line, TABLE_LINE):
        return False
    rows[-1].lines.append(line)
    return True
