"""Reads the texts of people and companies: the contact, and an address with a tax ID below it."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.teachable.v0001.flow import count_breaks, find_first, find_start, is_broken
from deterministic_parser.schemas.invoice.teachable.v0001.labels import TAX_ID, has_known_label, has_label, is_labelled

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.teachable.v0001.frame import Frame

AT = "@"


def read_contact(document: Document, frame: Frame, lines: Sequence[Text]) -> None:
    """Reads the name and the email address below it. Either can be missing."""
    end = frame.first_end
    with_at = [line for line in lines if AT in line.text]
    start = lines.index(with_at[0]) if with_at else len(lines)
    name, email = lines[:start], lines[start:]
    if has_label(lines) or count_breaks(frame, name, end):
        return
    is_understood = _is_email(email, end)
    if is_understood and len(with_at) <= 1 and _is_separate(name, email, end):
        document.data.read("contact_name", *name)
        document.data.read("contact_email", *email)


def read_party(document: Document, frame: Frame, name: str, lines: Sequence[Text]) -> None:
    """Reads an address, whose lines have no labels, and the tax ID, which is always the last."""
    start = find_first(lines, TAX_ID)
    if not read_address(document, name, lines[:start]):
        return
    last = lines[start:]
    label = find_start(last[0], TAX_ID) if last else None
    if label is None or count_breaks(frame, last, frame.right):
        return
    first, *others = last
    beside = first.within(left=label.right)
    printed = [beside, *others] if beside else others
    # A narrow column is as wide as its longest word, so a full line does not tell that the ID goes on.
    is_narrow = first.left > frame.second + frame.unit
    is_certain = len(printed) == 1 or not is_narrow
    if is_certain and not has_label(printed):
        document.label(label, TAX_ID)
        document.data.read(f"{name}_tax_id", *printed)


def read_address(document: Document, name: str, lines: Sequence[Text]) -> bool:
    """Reads an address, unless a line has a known label. It is free text, so a line may have a label of its own."""
    if any(map(has_known_label, lines)):
        return False
    document.data.read(name, *lines)
    for line in filter(is_labelled, lines):
        message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
        document.warn("labelled_line_in_text", message, line)
    return True


def _is_email(lines: Sequence[Text], end: float) -> bool:
    """Tells whether the lines are one long word."""
    has_space = any(" " in line.text for line in lines)
    pieces = [is_broken(*pair, end) for pair in pairwise(lines)]
    return not has_space and all(pieces)


def _is_separate(name: Sequence[Text], email: Sequence[Text], end: float) -> bool:
    """Tells whether the name certainly ends above the email address, whose first letters could be in the line above."""
    if not name or not email or " " in name[-1].text:
        return True
    return not is_broken(name[-1], email[0], end)
