"""Reads the buyer, its VAT number and the box beside them."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.linkedin.v0001.frame import (
    SAME_EDGE,
    SAME_HEIGHT,
    is_below,
    is_near,
    is_text,
    split_paragraphs,
)
from deterministic_parser.schemas.invoice.linkedin.v0001.label_rows import find_cells
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import BUYER, BUYER_TAX_ID, CLEAR_LABELS
from deterministic_parser.schemas.invoice.linkedin.v0001.vat_numbers import read_vat_number
from deterministic_parser.schemas.invoice.linkedin.v0001.wrapping import is_wrapped

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.linkedin.v0001.label_rows import Cell

    Lines = Sequence[Text]

BUYER_LABELS = (BUYER, BUYER_TAX_ID)
BOX_LEFT = 315
# From the labels of the buyer to the first line in the box.
BOX_START = 9.75
# From the name of the buyer to the postcode.
PLACE_DISTANCE = 23.3
# From the last line in the box to the heading of the table there is at least this. A box with less than four lines has
# more space, because it has a least height.
BELOW_BOX = 63


def find_parties_top(region: Text) -> float | None:
    """Finds where the labels of the buyer would stand if there is only the box."""
    starts = [cell.top for cell in region.cells if is_text(cell, BOX_LEFT)]
    return min(starts) - BOX_START if starts else None


def read_parties(document: Document, region: Text, top: float, summary: Text | None) -> None:
    """Reads the part between the row of the amount and the table."""
    box_left = BOX_LEFT - SAME_EDGE
    box = region.within(left=box_left).lines
    if box and _is_box(box, top, summary):
        read_free_text(document, "buyer_details", box, clear=CLEAR_LABELS)
    for cell in find_cells(region.within(right=box_left), BUYER_LABELS):
        if cell.has_value and _read_party(document, cell):
            document.label(cell.wording, cell.label)


def _read_party(document: Document, cell: Cell) -> bool:
    if cell.label is BUYER_TAX_ID:
        return read_vat_number(document, "buyer_vat_number", cell.lines, cell.right)
    name, *others = split_paragraphs(cell.lines)
    are_wrapped = [is_wrapped(lines, cell.right) for lines in (name, *others)]
    # Two paragraphs cannot stand at the same distance below the name, so there is only one.
    last = name[-1]
    are_near = [is_below(last, place[0], PLACE_DISTANCE) for place in others]
    if not all(are_wrapped) or not all(are_near):
        return False
    return read_free_text(document, "buyer", cell.lines, clear=CLEAR_LABELS)


def _is_box(lines: Lines, top: float, summary: Text | None) -> bool:
    """Tells whether all of it is one text in the box. The user breaks its lines, so their width says nothing."""
    is_first = is_near(lines[0].top, top + BOX_START, SAME_HEIGHT)
    are_texts = all(is_text(line, BOX_LEFT) for line in lines)
    if not is_first or not are_texts or len(split_paragraphs(lines)) > 1:
        return False
    lowest = lines[-1].top + BELOW_BOX
    return summary is None or summary.top >= lowest
