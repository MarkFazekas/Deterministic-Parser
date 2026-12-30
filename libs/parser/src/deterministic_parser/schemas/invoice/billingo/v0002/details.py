"""Finds and reads the three dates and the payment method, each in a column of its own with the value below its label.

A column without a value stays empty, and the others keep their places. In an unknown language only these places tell the
dates apart, so all four columns have to be there.
"""

from functools import partial
from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.entries import (
    PAYMENT_METHOD,
    Entry,
    Field,
    parse_date,
    parse_words,
    warn_about_state,
)
from deterministic_parser.schemas.invoice.billingo.geometry import are_different, follows, is_text_from, is_wrapped
from deterministic_parser.schemas.invoice.billingo.v0002 import labels
from deterministic_parser.schemas.invoice.billingo.v0002.frame import LEFT, LINE, SECOND_LEFT, TINY, USUAL

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

LABEL_TO_VALUE = 10.1
METHOD_WIDTH = 108.6

ISSUE_DATE = Field("issue_date", labels.ISSUE_DATE, parse_date)
SUPPLY_DATE = Field("supply_date", labels.SUPPLY_DATE, parse_date)
DUE_DATE = Field("due_date", labels.DUE_DATE, parse_date)
METHOD = Field(PAYMENT_METHOD, labels.PAYMENT_METHOD, partial(parse_words, labels.SEPARATE_LABELS))
DATES = (ISSUE_DATE, SUPPLY_DATE, DUE_DATE)


class Column(NamedTuple):
    """A field with the edges of its column."""

    field: Field
    left: float
    right: float


FIELDS = (*DATES, METHOD)
LEFTS = (LEFT, 177, SECOND_LEFT, 445.3)
RIGHTS = (*LEFTS[1:], inf)
COLUMNS = tuple(map(Column, FIELDS, LEFTS, RIGHTS, strict=True))


class Detail(NamedTuple):
    """What a column has, and which field its place means."""

    field: Field
    entry: Entry


def find_details_top(head: Text) -> float | None:
    """Finds the line with the labels: tiny texts at the edges of the columns, directly above usual ones."""
    lines = head.lines
    candidates = [line for line in lines if all(map(_is_label, line.cells))]
    for line in candidates:
        if any(_is_value(line, below) for below in lines):
            return line.top
    return None


def find_details(block: Text) -> Sequence[Detail]:
    """Splits the block into its columns. One that is not a label with its value is left out."""
    found = [_take_column(block, column) for column in COLUMNS]
    return list(filter(None, found))


def read_details(reader: Reader, details: Sequence[Detail]) -> None:
    """Reads each column whose label is certain."""
    if reader.is_foreign:
        if _is_certain(details):
            for detail in details:
                _read_detail(reader, detail)
            _warn_about_order(reader, details)
        return
    for detail in details:
        if detail.field.label.is_known(detail.entry.label.text):
            _read_detail(reader, detail)


def _is_label(cell: Text) -> bool:
    return any(is_text_from(cell, left, TINY) for left in LEFTS)


def _is_value(label: Text, line: Text) -> bool:
    are_in_columns = all(map(_is_in_column, line.cells))
    return are_in_columns and follows(label, line, LABEL_TO_VALUE)


def _is_in_column(cell: Text) -> bool:
    return any(is_text_from(cell, left, USUAL) for left in LEFTS)


def _take_column(block: Text, column: Column) -> Detail | None:
    lines = block.take_column_lines(left=column.left, right=column.right)
    if not lines or not _is_whole(lines, column.left):
        return None
    label, *parts = lines
    return Detail(column.field, Entry(label, parts, lines))


def _is_whole(lines: Lines, left: float) -> bool:
    """Tells whether these are a label and the lines of its value, each of which had no space on the one above."""
    label, *parts = lines
    if not parts or not is_text_from(label, left, TINY):
        return False
    are_in_place = all(is_text_from(part, left, USUAL) for part in parts)
    are_wrapped = all(_goes_on(*pair) for pair in pairwise(parts))
    return are_in_place and are_wrapped and follows(label, parts[0], LABEL_TO_VALUE)


def _goes_on(before: Text, after: Text) -> bool:
    return follows(before, after, LINE) and is_wrapped(before, after, METHOD_WIDTH)


def _read_detail(reader: Reader, detail: Detail) -> None:
    field, entry = detail
    found = field.parse(entry)
    # What cannot be read stays a leftover together with its label.
    if found is not None and reader.claim(entry.label, field.label):
        data = reader.document.data
        data.read(field.name, *entry.parts, convert=lambda _: found)
        warn_about_state(reader, entry, field)


def _is_certain(details: Sequence[Detail]) -> bool:
    """Tells whether all columns have a value of the right form, and a label of their own."""
    if len(details) != len(COLUMNS):
        return False
    found = [field.parse(entry) for field, entry in details]
    printed = [detail.entry.label for detail in details]
    return None not in found and are_different(printed)


def _warn_about_order(reader: Reader, details: Sequence[Detail]) -> None:
    """Says that nothing but the places tells which date is which."""
    labels_of_dates = [detail.entry.label for detail in details[: len(DATES)]]
    issue, supply, due = (f'"{label.text}"' for label in labels_of_dates)
    order = f"{issue} is the date of issue, {supply} that of the supply and {due} the due date"
    message = f"Only their order says that {order}."
    reader.document.warn("dates_by_order", message, labels_of_dates[0])
