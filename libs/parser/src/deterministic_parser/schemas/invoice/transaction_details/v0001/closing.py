"""Reads the small texts below the amounts: the link to an agreement, and the answer of the bank of a card."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import SMALL_SIZE
from deterministic_parser.schemas.invoice.transaction_details.v0001.texts import has_label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Frame, Lines, Range
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Sheet

# All lengths are in points at the usual scale, from the top of one line to that of the next one.
# From the net amount to the link to the agreement, and from there to the next part.
TO_AGREEMENT = (32.5, 34.8)
BELOW_AGREEMENT = (20.5, 29)
TO_CARD: Range = (26, 29)
# The link of the provider has neither digits nor labels, unlike data.
LINK = re.compile("[^0-9:.]+")


def read_below_amounts(sheet: Sheet, lines: Lines, last_row: Text, below: Text | None) -> None:
    """Reads the texts below the last row. Each of them can be missing."""
    if not lines:
        return
    above, distances = last_row, TO_CARD
    if not labels.CARD_DETAILS.is_known(lines[0].text):
        link, *lines = lines
        next_part = lines[0] if lines else below
        is_closed = sheet.frame.precedes(link, next_part, BELOW_AGREEMENT)
        if not is_closed or not _is_link(sheet.frame, link, last_row):
            return
        sheet.document.variable_text("agreement_terms", link)
        above, distances = link, BELOW_AGREEMENT
    if lines and sheet.frame.precedes(above, lines[0], distances):
        _read_card(sheet, lines, below)


def _is_link(frame: Frame, link: Text, last_row: Text) -> bool:
    """Tells whether the first line stands where the link does. It has no label, so nothing else may stand there."""
    is_near = frame.follows(last_row, link, TO_AGREEMENT)
    if link.page != last_row.page:
        _, longest = TO_AGREEMENT
        is_near = frame.goes_on(last_row, link, longest)
    if not is_near or not frame.is_line(link, SMALL_SIZE):
        return False
    is_data = LINK.fullmatch(link.text) is None or has_label(link)
    return not is_data and not labels.tells_of_return(link.text)


def _read_card(sheet: Sheet, lines: Lines, below: Text | None) -> None:
    """Reads the answer of the bank. Each of its lines has an own label, so these cause no warning."""
    label, *answers = lines
    if not answers or any(map(has_label, answers)):
        return
    is_closed = sheet.frame.precedes(answers[-1], below)
    if not is_closed or not blocks.is_block(sheet.frame, lines):
        return
    if sheet.document.label(label, labels.CARD_DETAILS):
        sheet.document.data.read("card_details", *answers)
