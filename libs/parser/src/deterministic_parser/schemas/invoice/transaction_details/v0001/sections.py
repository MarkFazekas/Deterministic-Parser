"""Reads the sections that have only one small text: the address, the hint about tracking numbers and the memo."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.texts import read_typed_text

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Section, Sheet

# What the payment provider says about the address, below its last line.
ADDRESS_STATES = frozenset(("Confirmed", "Unconfirmed"))
# Nobody writes this into an address, so it is another state, such as "Not confirmed", or one at a wrong place.
STATE_WORD = r"(?i:\b(?:un)?confirmed\b)"
# The provider's sentence about tracking numbers has neither digits nor labels, unlike data.
SENTENCE = re.compile(r"[^0-9:]+[.]")


def read_address(sheet: Sheet, section: Section) -> None:
    """Reads the address, and whether it is confirmed."""
    if not blocks.is_between(sheet.frame, *section):
        return
    lines = list(section.lines)
    states = []
    if lines[-1].text in ADDRESS_STATES:
        states.append(lines.pop())
    if not lines or any(line.search(STATE_WORD) for line in lines):
        return
    if read_free_text(sheet.document, "billing_address", lines, clear=labels.CLEAR_LABELS):
        sheet.document.label(section.heading, labels.BILLING_ADDRESS)
        sheet.document.data.read("billing_address_status", *states)


def read_tracking(sheet: Sheet, section: Section) -> None:
    """Reads the hint of the provider that a tracking number can be added. A number itself stays a leftover."""
    text = "\n".join(line.text for line in section.lines)
    is_whole = blocks.is_between(sheet.frame, *section)
    if not is_whole or not SENTENCE.fullmatch(text):
        return
    if blocks.are_full(sheet.frame, section.lines, sheet.frame.width):
        sheet.document.label(section.heading, labels.TRACKING)
        sheet.document.variable_text("tracking", *section.lines)


def read_memo(sheet: Sheet, section: Section) -> None:
    """Reads the memo, which is the end of the page."""
    is_whole = blocks.is_between(sheet.frame, *section)
    if is_whole and read_typed_text(sheet.document, "memo", section.lines):
        sheet.document.label(section.heading, labels.MEMO)
