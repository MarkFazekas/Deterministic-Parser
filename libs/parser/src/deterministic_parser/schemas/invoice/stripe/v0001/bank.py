"""Reads the bank details, which have a heading with the amount and a short text above them."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.stripe.v0001.amounts import drop_code
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE
from deterministic_parser.schemas.invoice.stripe.v0001.labels import BANK_DETAILS, FORMS
from deterministic_parser.schemas.invoice.stripe.v0001.pairs import PairReader, find_start

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.stripe.v0001.pairs import Pair

WIRE_HEADING = "Pay with ACH or wire transfer"
# In units of the usual font size, from the left edge.
DETAILS_END = 30.75
# From the top of one line to the top of the next.
TEXT_TO_DETAILS = 1.92
CLEARLY_LARGER = 1.7


def find_bank(frame: Frame, lines: Sequence[Text], amount: str) -> int:
    """Returns the place of the last heading, because the text above may have the same words, or that of the end."""
    headings = (WIRE_HEADING, f"Pay {drop_code(amount)} with a bank transfer")
    found = len(lines)
    for place, line in enumerate(lines):
        if line.text in headings and frame.is_text(line):
            found = place
    return found


def read_bank(document: Document, frame: Frame, lines: Sequence[Text]) -> None:
    """Reads the heading, the text and the details, if they are at their places."""
    heading = lines[0]
    count = _count_text_lines(frame, lines)
    text = lines[1:count]
    details = lines[count:]
    start = find_start(details, (label for _, label in BANK_DETAILS))
    if start is None or not _is_note(frame, text, details[0]):
        return
    document.fixed_text(heading, heading.text)
    page = document.pages[heading.page - 1]
    document.variable_text("bank_transfer_note", page.pick(text))
    end = frame.place(DETAILS_END)
    _read_details(document, PairReader(frame, start, end).group(details))


def _read_details(document: Document, pairs: Sequence[Pair]) -> None:
    """Reads the details, whose labels always come in the same order."""
    waiting = iter(BANK_DETAILS)
    for pair in pairs:
        wording = "\n".join(line.text for line in pair.label)
        if any(map(_has_other_label, pair.text)):
            return
        for name, label in waiting:
            if label.is_known(wording):
                document.label(pair.label[0], label)
                document.data.read(name, *pair.text, convert=FORMS[name])
                break


def _is_note(frame: Frame, text: Sequence[Text], below: Text) -> bool:
    """Tells whether the text has its narrow width and the right distance from the details."""
    if not text:
        return False
    is_near = frame.is_below(text[-1], below, TEXT_TO_DETAILS)
    end = frame.place(DETAILS_END)
    are_inside = [frame.is_text_between(line, frame.left, end) for line in text]
    return is_near and all(are_inside)


def _has_other_label(line: Text) -> bool:
    """Tells whether a label follows behind a text. At its start, the wording can only belong to the text."""
    found = [line.find_words(label, any_case=True) for _, label in BANK_DETAILS]
    lefts = [words.left for words in found if words]
    return any(left > line.left for left in lefts)


def _count_text_lines(frame: Frame, lines: Sequence[Text]) -> int:
    """Counts the lines up to the first space between two of them."""
    for count, pair in enumerate(pairwise(lines), start=1):
        distance = frame.measure(*pair)
        if distance > CLEARLY_LARGER or not frame.follows(*pair, LINE):
            return count
    return len(lines)
