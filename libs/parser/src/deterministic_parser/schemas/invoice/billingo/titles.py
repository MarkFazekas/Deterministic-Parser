"""Reads the title and the number of the document, which stand at the top of every design."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.codes import USUAL_NUMBER, is_code
from deterministic_parser.schemas.invoice.billingo.geometry import goes_on, join
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines

CONTRADICTION = "contradictory_kind"


def read_title(document: Document, title: Text, kinds: Mapping[Label, str]) -> str | None:
    """Reads the title, and returns the kind of the document if the title says it."""
    document.data.read("title", title)
    known = [label for label in kinds if label.is_known(title.text)]
    kind = kinds[known[0]] if known else None
    if kind:
        document.data.derive("kind", kind)
    else:
        start = f'The title "{title.text}" does not say for certain what kind of document it is'
        message = f"{start}, so `kind` is empty; it may be an invoice, a proforma, a correction, a cancellation or an advance invoice."
        document.warn("unknown_kind", message, title)
    return kind


def read_number(document: Document, lines: Lines, form: str, width: float) -> str:
    """Reads the number of the document, which has no label, and returns it."""
    number = join_number(lines, form, width)
    if number is None:
        return ""
    document.data.read("invoice_number", *lines, convert=lambda _: number)
    warn_about_form(document, lines[0], "the number of a document", USUAL_NUMBER, number)
    return number


def join_number(lines: Lines, form: str, width: float) -> str | None:
    """Puts a number together that can be broken where its line is full. A word below it is no part of it."""
    number = join(lines)
    has_word = any(line.search("[0-9]") is None for line in lines)
    pairs = pairwise(lines)
    are_full = all(goes_on(*pair, width) for pair in pairs)
    is_whole = are_full and not has_word
    return number if is_whole and is_code(form, number) else None
