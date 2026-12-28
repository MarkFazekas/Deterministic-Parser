"""Finds the parts of the receipt before anything is read."""

from functools import partial
from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import (
    SMALL_SIZE,
    TITLE_SIZE,
    USUAL_SIZE,
    Frame,
)
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import AMOUNT_PAID, SUBTOTAL, TITLE, TOTAL

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Lines


class Parts(NamedTuple):
    """The parts of the receipt from top to bottom."""

    frame: Frame
    # The seller beside its address.
    header: Lines
    title: Text
    amount_label: Text
    # The amount, which can have a line in common with the title.
    paid: Lines
    # The line with the labels of the five columns, and the lines below it.
    details: Lines
    product: Lines
    # From the subtotal to the line above the total.
    rows: Lines
    # The line of the total and everything below it.
    total: Lines


def find_parts(pages: Sequence[Text]) -> Parts:
    """Finds the parts by the labels that are always printed."""
    title = pages[0].find_words(TITLE)
    if title is None or not title.is_single:
        message = "The title is not on one line of the first page"
        raise SchemaError(message)
    lines = [line for page in pages for line in page.lines]
    unit = title.size / TITLE_SIZE
    smallest = USUAL_SIZE * unit + 1
    total = _find_only(lines, TOTAL, lambda line: line.size > smallest)
    frame = Frame(title.left, total.right, unit)
    # The name of the product can start with the same word, but at another edge.
    subtotal = _find_only(lines, SUBTOTAL, partial(_starts_at, frame, total.left))
    amount_label = _find_only(lines, AMOUNT_PAID, lambda line: line.left > title.right)
    places = map(lines.index, (amount_label, subtotal, total))
    return _split(frame, title, lines, *places)


def _split(frame: Frame, title: Text, lines: Lines, *places: int) -> Parts:
    """Cuts the lines at the places of the label of the paid amount, the subtotal and the total."""
    amount_label, subtotal, total = places
    after_label = lines[amount_label + 1 : subtotal]
    paid = _take_lines(frame, after_label, TITLE_SIZE)
    rest = after_label[len(paid) :]
    details = _take_lines(frame, rest, SMALL_SIZE)
    return Parts(
        frame=frame,
        header=lines[:amount_label],
        title=title,
        amount_label=lines[amount_label],
        paid=paid,
        details=details,
        product=rest[len(details) :],
        rows=lines[subtotal:total],
        total=lines[total:],
    )


def _find_only(lines: Lines, label: Label, is_possible: Callable[[Text], bool]) -> Text:
    """Returns the only line that starts with a label at its place."""
    possible = [line for line in lines if is_possible(line)]
    found = [line for line in possible if _starts_with(line, label)]
    if len(found) != 1:
        message = f'The receipt does not have exactly one label "{label.role}" at its place'
        raise SchemaError(message)
    return found[0]


def _starts_at(frame: Frame, edge: float, line: Text) -> bool:
    return frame.is_near(line.left, edge)


def _starts_with(line: Text, label: Label) -> bool:
    start = line.find_words(label)
    return start is not None and start.left == line.left


def _take_lines(frame: Frame, lines: Lines, size: float) -> Lines:
    """Takes the lines at the start that have this size."""
    return list(takewhile(lambda line: frame.has_size(line, size), lines))
