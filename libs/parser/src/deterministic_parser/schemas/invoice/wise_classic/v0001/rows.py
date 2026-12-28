"""Finds the rows between the items and the total, and the total itself."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.wise_classic.v0001.amounts import find_style, parse_signed_money
from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import is_at, take_block
from deterministic_parser.schemas.invoice.wise_classic.v0001.runs import Run
from deterministic_parser.schemas.invoice.wise_classic.v0001.words import is_single, join_lines, split_at_gaps

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.amounts import Style
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame
    from deterministic_parser.schemas.money import Money

# A label and an amount.
ROW_PARTS = 2
ROW_DISTANCE = (1.76, 0.18)
LABEL_DISTANCE = (2.92, 0.25)
# From the label to the total, and between its lines if it is very long.
TOTAL_DISTANCES = ((3.63, 0.22), (3.15, 0.2))

# The largest space left of a full line of the total: less than one of its large digits.
FULL_LINE = 1.4


class Row(NamedTuple):
    """A label and its amount."""

    label: Text
    amount: Text


class Total(NamedTuple):
    """The total with its label. A very long one takes several lines."""

    label: Text
    lines: Sequence[Text]
    money: Money


class Closing(NamedTuple):
    """The rows, the total below them, and how all amounts are printed."""

    rows: Sequence[Row]
    total: Total
    style: Style


def find_start(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the first line with a small label beside an amount."""
    for index, line in enumerate(lines):
        row = _find_row(frame, line)
        if row and parse_signed_money(row.amount.text):
            return index
    message = "The totals are missing"
    raise SchemaError(message)


def find_totals(frame: Frame, lines: Sequence[Text]) -> Closing:
    """Finds the rows that follow each other, and the total below them."""
    sides = [frame.cut_before(line, frame.middle)[1] for line in lines]
    sides = list(filter(None, sides))
    rows = _take_rows(frame, sides)
    below = sides[len(rows) :]
    total = _find_total(frame, rows[-1], below)
    style = find_style(total.money) if total else None
    if total is None or style is None:
        message = "The total is missing"
        raise SchemaError(message)
    return Closing(rows, total, style)


def _find_row(frame: Frame, line: Text) -> Row | None:
    _, side = frame.cut_before(line, frame.middle)
    parts = split_at_gaps(side)
    if len(parts) != ROW_PARTS:
        return None
    label, amount = parts
    is_label = frame.is_small(label) and is_single(label)
    is_row = is_label and frame.is_usual(amount) and _is_at_the_end(frame, amount)
    return Row(label, amount) if is_row else None


def _take_rows(frame: Frame, sides: Sequence[Text]) -> list[Row]:
    rows: list[Row] = []
    for side in sides:
        row = _find_row(frame, side)
        above = rows[-1:]
        if row is None or not _is_next(frame, above, row):
            break
        rows.append(row)
    return rows


def _is_next(frame: Frame, above: Sequence[Row], after: Row) -> bool:
    if not above:
        return True
    before = above[-1]
    is_near = is_at(frame.measure(before.label, after.label), ROW_DISTANCE)
    return is_near and frame.is_same(before.label.right, after.label.right)


def _find_total(frame: Frame, last_row: Row, sides: Sequence[Text]) -> Total | None:
    """Finds the total: a large amount below a label that is alone on its line. Both end where the table ends."""
    if not sides:
        return None
    label, *others = sides
    is_label = frame.is_small(label) and _is_at_the_end(frame, label)
    distance = frame.measure(last_row.label, label)
    if not is_label or not is_at(distance, LABEL_DISTANCE):
        return None
    aligned = [side for side in others if _is_at_the_end(frame, side)]
    large = list(filter(frame.is_large, aligned))
    lines = take_block(frame, label, large, TOTAL_DISTANCES)
    # It only goes on in the next line if a line has no more space for a digit.
    end = frame.middle + FULL_LINE * frame.unit
    is_whole = Run(lines).has_full_lines(end)
    money = parse_signed_money(join_lines(lines))
    return Total(label, lines, money) if money and is_whole else None


def _is_at_the_end(frame: Frame, text: Text) -> bool:
    return is_single(text) and frame.is_same(text.right, frame.right)
