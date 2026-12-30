"""Reads the title, the number of the document and the last line of each page."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.innvoice.v0001.labels import (
    FIELD_LABELS,
    INVOICE,
    INVOICE_NUMBER,
    PROFORMA,
    SUPPLY_DATE,
    TERMS,
)
from deterministic_parser.schemas.invoice.innvoice.v0001.values import parse_document_number
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import Foot, Top

KINDS = ((INVOICE, "invoice"), (PROFORMA, "proforma"))


def read_title(document: Document, lines: Sequence[Text]) -> str | None:
    """Reads the title as it is printed, and returns the kind if the title is a known one."""
    title = document.pages[0].pick(lines)
    is_label = any(label.resembles(title.text) for label in FIELD_LABELS)
    if is_label or title.search("[0-9:]"):
        return None
    document.data.read("title", title)
    for label, kind in KINDS:
        if label.is_known(title.text):
            document.data.derive("kind", kind)
            return kind
    message = f'"{title.text}" is not a known title, so `kind` is empty; it may be an invoice or a proforma.'
    document.warn("unknown_kind", message, title)
    return None


def check_kind(document: Document, top: Top, kind: str | None) -> None:
    """Warns if a known title contradicts the row of dates, in which only an invoice has a date of supply."""
    has_supply_date = bool(top.term_labels[TERMS.index(SUPPLY_DATE)])
    if kind and has_supply_date != (kind == "invoice"):
        state = "a" if has_supply_date else "no"
        message = f'The title says that this is of the kind "{kind}", but it has {state} place for a date of supply.'
        document.warn("contradictory_kind", message, top.term_labels[0].page)


def read_number(claims: Claims, top: Top, feet: Sequence[Foot]) -> None:
    """Reads the number of the document, which the last line of each page repeats.

    A digit that touches one of them makes them differ, and then both stay leftovers. So the form can be the shared one,
    because each issuer has a form of its own. If the same text touches both, that form does not notice digits in front
    or behind, nor a word in capitals in front, as in "PAID2031/000473".
    """
    if top.number_label is None or not claims.label(top.number_label, INVOICE_NUMBER):
        return
    number = top.number
    repeated = [foot.number for foot in feet if foot.number]
    if number is None or len(repeated) != len(feet):
        return
    if any(other.text != number.text for other in repeated):
        return
    if claims.document.data.read("invoice_number", number, convert=parse_document_number):
        warn_about_form(claims.document, number, "the number of a document")
        for other in repeated:
            claims.document.fixed_text(other, number.text)


def read_feet(claims: Claims, feet: Sequence[Foot]) -> None:
    """Returns what the program prints about itself, and the numbers of the pages if they are those of the file."""
    document = claims.document
    program = feet[0].program
    document.variable_text("program", program)
    if program:
        claims.warn_about_state(program)
        for other in feet[1:]:
            if other.program:
                document.fixed_text(other.program, program.text)
    numbers = [foot.page_number for foot in feet]
    pages = map(str, range(1, len(feet) + 1))
    expected = [f"{page}/{len(feet)}" for page in pages]
    if [number.text for number in numbers] == expected:
        document.variable_text("page_numbers", *numbers)
