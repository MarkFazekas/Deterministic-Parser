"""Reads the terms and the bank details beside the totals. Both may be missing or continue on the next page."""

from itertools import takewhile
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import (
    MOST_LINES,
    WRAPPED,
    Distance,
    is_at,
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
SAME_TOP: Distance = (0, 0.15)
# From the last line of the terms to the label of the bank details.
BLOCK_DISTANCE = (1.66, 0.19)


def read_closing(
    document: Document,
    frame: Frame,
    lines: Sequence[Text],
    second_row: Text,
) -> None:
    """Reads the lines from the first row of the totals on. The first label stands beside the second row."""
    sides = [line.cut_before(frame.middle)[0] for line in lines]
    column = frame.take_aligned(sides, frame.left)
    above = second_row
    distance = SAME_TOP
    terms = _take_block(frame, column, TERMS_DISTANCES)
    if terms and all(map(frame.is_usual, terms[1:])):
        if not _is_below(document, frame, above, terms, distance):
            return
        _read_block(document, "terms", TERMS, terms)
        column = column[len(terms) :]
        above = terms[-1]
        distance = BLOCK_DISTANCE
    details = _take_block(frame, column, BANK_DISTANCES)
    is_small = all(map(frame.is_small, details))
    if is_small and _is_below(document, frame, above, details, distance):
        _read_block(document, "bank_details", BANK_DETAILS, details)


def _take_block(
    frame: Frame,
    lines: Sequence[Text],
    distances: tuple[Distance, Distance],
) -> list[Text]:
    """Takes a label and the text below it, which has one size, or nothing if the distances are other ones."""
    label, *others = lines or (None,)
    if label is None or not others or not frame.is_small(label):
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
    if document.label_by_place(block[0], label):
        document.data.read(name, *block[1:])


def _is_below(
    document: Document,
    frame: Frame,
    above: Text,
    block: Sequence[Text],
    distance: Distance,
) -> bool:
    """Tells whether there is a block where it must be. All of it moves to the next page if it has no space."""
    if not block:
        return False
    label = block[0]
    if label.page == above.page:
        return is_at(frame.measure(above, label), distance)
    page = document.pages[label.page - 1]
    whole = page.pick(_keep_page(block, label.page))
    usual, _ = distance
    return frame.goes_on(above, whole, usual)


def _keep_page(lines: Sequence[Text], number: int) -> list[Text]:
    return [line for line in lines if line.page == number]
