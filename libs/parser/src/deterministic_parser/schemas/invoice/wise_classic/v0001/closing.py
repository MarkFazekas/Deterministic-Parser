"""Reads the terms and the bank details beside the totals. Both may be missing or continue on the next page."""

from itertools import takewhile
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import (
    MOST_LINES,
    WRAPPED,
    Distance,
    is_at,
    is_at_the_top,
    take_block,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame

TERMS = Label("terms", "TERMS")
BANK_DETAILS = Label("bank details", "BANK ACCOUNT DETAILS")
# The distance from the label to the text, and from there on. The size of the text tells the two blocks apart too.
TERMS_DISTANCES = ((2.17, 0.17), WRAPPED)
BANK_DISTANCES = ((2.86, 0.25), (1.17, 0.1))
# The first label has the same top as that of the second row.
SAME_TOP = (0, 0.15)
# From the last line of the terms to the label of the bank details.
BLOCK_DISTANCE = (1.66, 0.19)


def read_closing(
    document: Document,
    frame: Frame,
    lines: Sequence[Text],
    second_row: Text,
) -> None:
    """Reads the lines from the first row of the totals on. The first label stands beside the second row."""
    sides = [frame.cut_before(line, frame.middle)[0] for line in lines]
    column = frame.take_aligned(sides, frame.left)
    if not _is_below(frame, second_row, column[:1], SAME_TOP):
        return
    terms = _take_block(frame, column, TERMS_DISTANCES)
    if terms and all(map(frame.is_usual, terms[1:])):
        _read_block(document, "terms", TERMS, terms)
        column = column[len(terms) :]
        last = terms[-1]
        if not _is_below(frame, last, column[:1], BLOCK_DISTANCE):
            return
    details = _take_block(frame, column, BANK_DISTANCES)
    if all(map(frame.is_small, details)):
        _read_block(document, "bank_details", BANK_DETAILS, details)


def _take_block(
    frame: Frame,
    lines: Sequence[Text],
    distances: tuple[Distance, Distance],
) -> list[Text]:
    """Takes a label and the text below it, which has one size, or nothing if the distances are other ones."""
    label, *others = lines
    if not others or not frame.is_small(label):
        return []
    is_same_size = frame.is_small if frame.is_small(others[0]) else frame.is_usual
    below = list(takewhile(is_same_size, others))
    text = take_block(frame, label, below, distances, MOST_LINES)
    return [label, *text] if text else []


def _read_block(
    document: Document,
    name: str,
    label: Label,
    block: Sequence[Text],
) -> None:
    if block and document.label_by_place(block[0], label):
        document.data.read(name, *block[1:])


def _is_below(
    frame: Frame,
    above: Text,
    below: Sequence[Text],
    distance: Distance,
) -> bool:
    """Tells whether there is a label where it must be. It moves to the next page if its block has no space."""
    if not below:
        return False
    label = below[0]
    if label.page == above.page + 1:
        return is_at_the_top(frame, label)
    return is_at(frame.measure(above, label), distance)
