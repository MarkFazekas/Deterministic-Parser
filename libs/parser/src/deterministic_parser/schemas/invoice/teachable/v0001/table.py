"""Finds the product and the totals: a row for each amount, and the total one line above its label."""

import re
from dataclasses import dataclass, field
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.currencies import CODES, can_stand_for
from deterministic_parser.schemas.invoice.teachable.v0001.flow import is_between, is_wrapped
from deterministic_parser.schemas.invoice.teachable.v0001.frame import Frame
from deterministic_parser.schemas.money import parse_money
from deterministic_parser.schemas.spacing import measure_distance

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.text_flow import TextFlow

TOTAL_LINE = re.compile(r"Total \((?P<code>[A-Z]{3})\)")
# From the amount of the total to its label.
TOTAL_DISTANCE = (0.8, 1.05)
# From the last line of a row to the next row.
ROW_DISTANCE = (1.65, 2)
# The start of a row that has other rows above it.
LATER_ROW = r"^(?:Discount|Subtotal|Tax)\b"


class Total(NamedTuple):
    """The total and its currency."""

    frame: Frame
    # The number of lines above it.
    line_count: int
    amount: Text
    label: Text
    currency: str
    symbol: str


@dataclass(frozen=True, slots=True)
class Row:
    """An amount and the lines of its label."""

    amount: Text
    label: list[Text] = field(default_factory=list)


def find_total(lines: Sequence[Text], flow: TextFlow) -> Total:
    """Finds the total. Its amount and its label give the edges of the content."""
    pairs = enumerate(pairwise(lines))
    candidates = [_understand_total(index, pair, flow) for index, pair in pairs]
    found = list(filter(None, candidates))
    if len(found) != 1:
        message = "The receipt does not have exactly one total"
        raise SchemaError(message)
    return found[0]


def find_start(lines: Sequence[Text], total: Total) -> int:
    """Finds the first line of the table, which goes up from the total to the previous part of the receipt."""
    start = total.line_count
    above = lines[:start]
    for before in reversed(above):
        if not _is_in_table(before, lines[start], total):
            break
        start -= 1
    return start


def find_rows(frame: Frame, lines: Sequence[Text]) -> list[Row]:
    """Finds the rows above the total."""
    rows: list[Row] = []
    pairs = zip((None, *lines), lines, strict=False)
    for before, line in pairs:
        label, _ = frame.split(line, frame.second)
        amount = _find_amount(frame, line)
        if amount is None:
            _continue_label(frame, rows[-1:], label)
        elif _is_new_row(before, line):
            rows.append(Row(amount, [label] if label else []))
    return rows


def _understand_total(index: int, lines: tuple[Text, Text], flow: TextFlow) -> Total | None:
    amount, label = lines
    match = TOTAL_LINE.fullmatch(label.text)
    money = parse_money(amount.text)
    if match is None or money is None:
        return None
    currency = match["code"]
    frame = Frame(label.left, amount.right, label.size, flow)
    distance = measure_distance(amount, label)
    is_beside = is_between(distance, TOTAL_DISTANCE) and _is_in_second_column(frame, amount)
    is_understood = currency in CODES and can_stand_for(money.symbol, currency)
    if not is_beside or not is_understood:
        return None
    return Total(frame, index, amount, label, currency, money.symbol)


def _is_in_table(before: Text, line: Text, total: Total) -> bool:
    """Tells whether the line above a line of the table is in the table too."""
    if before.page == line.page:
        return measure_distance(before, line) <= max(ROW_DISTANCE)
    # The table can only have started on the page before if this is not its first row.
    return line is total.amount or line.search(LATER_ROW) is not None


def _find_amount(frame: Frame, line: Text) -> Text | None:
    """Finds the amount, which ends at the right edge."""
    amount = line.cells[-1]
    is_beside = _is_in_second_column(frame, amount) and frame.is_usual(amount)
    return amount if is_beside and frame.is_same(amount.right, frame.right) else None


def _is_in_second_column(frame: Frame, amount: Text) -> bool:
    return amount.is_single and amount.left > frame.second


def _is_new_row(before: Text | None, line: Text) -> bool:
    if before is None or before.page != line.page:
        return True
    return is_between(measure_distance(before, line), ROW_DISTANCE)


def _continue_label(frame: Frame, rows: Sequence[Row], label: Text | None) -> None:
    """Adds a line to the label of the last row, if there is one and the line can only be the rest of the one above."""
    for row in rows:
        before = row.label[-1] if row.label else None
        if before and label and is_wrapped(frame, before, label, frame.first_end):
            row.label.append(label)
