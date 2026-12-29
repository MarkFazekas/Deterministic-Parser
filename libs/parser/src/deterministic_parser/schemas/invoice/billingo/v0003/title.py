"""Reads the title, the kind of the document and its number.

The kind decides what the document is worth: a proforma is no invoice. So only a known wording of the title says it, and
nothing else ever does.
"""

from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.v0003 import labels
from deterministic_parser.schemas.invoice.billingo.v0003.codes import (
    PLAIN_NUMBER,
    YEAR_NUMBER,
    fits,
    is_document_number,
)
from deterministic_parser.schemas.invoice.billingo.v0003.frame import goes_on, join

if TYPE_CHECKING:
    from collections.abc import Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label
    from deterministic_parser.schemas.invoice.billingo.v0003.frame import Lines
    from deterministic_parser.schemas.invoice.billingo.v0003.pages import Page

PROFORMA = "proforma"
KINDS: Mapping[Label, str] = MappingProxyType({labels.INVOICE: "invoice", labels.PROFORMA: PROFORMA})
# A line of the number ends before this edge, with a logo beside it or without one.
NUMBER_RIGHT = 556.3
CONTRADICTION = "contradictory_kind"


def read_title(document: Document, page: Page) -> str | None:
    """Reads the title, and returns the kind of the document if the title says it."""
    title = page.title
    document.data.read("title", title)
    known = [label for label in KINDS if label.is_known(title.text)]
    kind = KINDS[known[0]] if known else None
    if kind:
        document.data.derive("kind", kind)
    else:
        start = f'The title "{title.text}" does not say for certain what kind of document it is'
        message = f"{start}, so `kind` is empty; it may be an invoice, a proforma, a correction, a cancellation or an advance invoice."
        document.warn("unknown_kind", message, title)
    return kind


def read_number(document: Document, page: Page) -> str:
    """Reads the number of the document, which has no label, and returns it."""
    number = _join_number(page.number, NUMBER_RIGHT - page.title.left)
    if number is None:
        return ""
    document.data.read("invoice_number", *page.number, convert=lambda _: number)
    return number


def check_kind(document: Document, kind: str, number: str, total: Decimal) -> None:
    """Warns if another part does not fit the kind. It is no proof, so the kind stays as it is printed."""
    start = f'The title says that this is of the kind "{kind}", but'
    other_form = YEAR_NUMBER if kind == PROFORMA else PLAIN_NUMBER
    if fits(other_form, number):
        document.warn(CONTRADICTION, f'{start} its number is "{number}".')
    if total < 0:
        document.warn(CONTRADICTION, f"{start} its total is {total}.")


def _join_number(lines: Lines, width: float) -> str | None:
    """Puts a number together that can be broken where its line is full. A word below it is no part of it."""
    number = join(lines)
    has_word = any(line.search("[0-9]") is None for line in lines)
    pairs = pairwise(lines)
    are_full = all(goes_on(*pair, width) for pair in pairs)
    is_whole = are_full and not has_word
    return number if is_whole and is_document_number(number) else None
