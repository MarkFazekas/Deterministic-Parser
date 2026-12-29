"""Reads the sections that have only one text: the address and the hint about tracking numbers."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.transaction_details import blocks, labels

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.parts import Section, Sheet

# What the payment provider says about the address, below its last line.
ADDRESS_STATES = frozenset(("Confirmed", "Unconfirmed"))
# Nobody writes this into an address, so it is another state, such as "Not confirmed", or one at a wrong place or with
# another text on it.
STATE_WORD = "(?i:confirmed)"
# The provider's sentence about tracking numbers has neither digits nor labels, unlike data.
SENTENCE = re.compile(r"[^0-9:]+[.]")


def read_address(sheet: Sheet, section: Section) -> None:
    """Reads the address, and whether it is confirmed."""
    if not blocks.is_between(sheet.frame, section):
        return
    lines = list(section.lines)
    states = []
    if lines[-1].text in ADDRESS_STATES:
        states.append(lines.pop())
    if not lines or any(map(_has_state, lines)):
        return
    if read_free_text(sheet.document, "billing_address", lines, clear=labels.CLEAR_LABELS):
        sheet.document.label(section.heading, labels.BILLING_ADDRESS)
        sheet.document.data.read("billing_address_status", *states)


def _has_state(line: Text) -> bool:
    """Tells whether a line of the address says something about it or about the payment."""
    is_state = labels.STATE.fullmatch(line.text) is not None
    return is_state or line.search(STATE_WORD) is not None


def read_tracking(sheet: Sheet, section: Section) -> None:
    """Reads the hint of the provider that a tracking number can be added. A number itself stays a leftover."""
    text = "\n".join(line.text for line in section.lines)
    frame, form = sheet.frame, sheet.frame.design.tracking
    is_whole = blocks.is_between(frame, section, form)
    if not is_whole or not SENTENCE.fullmatch(text) or labels.tells_of_return(text):
        return
    width = frame.width - form.indent - form.space
    if blocks.are_full(frame, section.lines, width):
        sheet.document.label(section.heading, labels.TRACKING)
        sheet.document.variable_text("tracking", *section.lines)
