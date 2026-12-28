"""Reads the texts of people and companies: the contact, and an address with a tax ID below it."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.teachable.v0001.flow import count_breaks, find_first, find_start, is_broken
from deterministic_parser.schemas.invoice.teachable.v0001.labels import TAX_ID, has_label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

AT = "@"


def read_contact(document: Document, lines: Sequence[Text], end: float) -> None:
    """Reads the name and the email address below it, whose lines wrap at an edge. Either can be missing."""
    with_at = [line for line in lines if AT in line.text]
    start = lines.index(with_at[0]) if with_at else len(lines)
    name, email = lines[:start], lines[start:]
    is_name = count_breaks(name, end) == 0 and not has_label(name)
    is_understood = is_name and _is_email(email, end)
    if is_understood and len(with_at) <= 1 and _is_separate(name, email, end):
        document.data.read("contact_name", *name)
        document.data.read("contact_email", *email)


def read_party(document: Document, name: str, lines: Sequence[Text], end: float) -> None:
    """Reads an address, whose lines have no labels, and the tax ID, which is always the last."""
    start = find_first(lines, TAX_ID)
    if has_label(lines[:start]):
        return
    document.data.read(name, *lines[:start])
    last = lines[start:]
    if last and not count_breaks(last, end):
        _read_tax_id(document, f"{name}_tax_id", last)


def _read_tax_id(document: Document, name: str, lines: Sequence[Text]) -> None:
    first, *others = lines
    label = find_start(first, TAX_ID)
    if label is None:
        return
    beside = first.within(left=label.right)
    if not beside.find_words(TAX_ID):
        document.label(label, TAX_ID)
        document.data.read(name, beside, *others)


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
