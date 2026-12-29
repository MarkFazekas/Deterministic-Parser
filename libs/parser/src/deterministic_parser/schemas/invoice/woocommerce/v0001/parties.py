"""Reads the seller and the buyer, whose lines have no labels, apart from the tax number of the buyer."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.woocommerce.v0001.labels import CLEAR_LABELS, TAX_NUMBER

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame, Lines

BUYER_WIDTH = 164.3
# It has a digit and no space, and is not a date.
TAX_CODE = re.compile(r"(?=.*[0-9])(?![0-9]+([./-])[0-9]+\1[0-9]+$)[A-Z0-9]+(?:[./-][A-Z0-9]+)*")


class _TaxNumber(NamedTuple):
    """The line with the label, and all parts of the number."""

    label: Text
    parts: Lines
    lines: Lines


def read_seller(document: Document, lines: Lines) -> None:
    """Reads the name and the address."""
    read_free_text(document, "seller", lines, clear=CLEAR_LABELS)


def read_buyer(document: Document, frame: Frame, lines: Lines) -> None:
    """Reads the tax number, and all other lines as the name and the address."""
    found = _find_tax_number(document, frame, lines)
    taken = found.lines if found else ()
    others = [line for line in lines if line not in taken]
    if not read_free_text(document, "buyer", others, clear=(*CLEAR_LABELS, TAX_NUMBER)):
        return
    if found and document.data.read("buyer_tax_number", *found.parts, convert=_parse_code):
        document.label(found.label, TAX_NUMBER)


def _find_tax_number(document: Document, frame: Frame, lines: Lines) -> _TaxNumber | None:
    """Finds the only line that starts with the label. A second one stays in the address, which is then not read."""
    for place, line in enumerate(lines):
        found = document.split_label(line, TAX_NUMBER)
        if found and found.rest:
            return _TaxNumber(found.wording, (found.rest,), (line,))
        if found and found.rest is not None:
            parts = _find_long_code(frame, line, lines[place + 1 :])
            return _TaxNumber(found.wording, parts, (line, *parts)) if parts else None
    return None


def _find_long_code(frame: Frame, label: Text, below: Lines) -> Lines:
    """Finds a number that had no space behind its label. It goes on as long as its lines are full."""
    if not below or not frame.is_wrapped(label, below[0], BUYER_WIDTH):
        return ()
    parts = [below[0]]
    for before, after in pairwise(below):
        if not frame.is_broken(before, after, BUYER_WIDTH):
            break
        parts.append(after)
    return parts


def _parse_code(text: str) -> str | None:
    return text if TAX_CODE.fullmatch(text.replace("\n", "")) else None
