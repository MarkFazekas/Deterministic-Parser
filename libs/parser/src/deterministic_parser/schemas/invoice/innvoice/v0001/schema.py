"""Reads the invoices and proformas of an online billing program, in any language.

From top to bottom: the title and the number, a box for the seller and one for the buyer, the payment method with three
dates, the items, a summary of the VAT rates, the amount payable and notes.

The originals are in another language than the samples. So the schema finds everything by its place and its form first,
and then asks whether the language is known. If it is, each label must have a known wording. If it is not, the place,
the forms of the numbers and the dates, and the sums must tell what each text is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.innvoice.v0001.amounts import read_amounts
from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
from deterministic_parser.schemas.invoice.innvoice.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.innvoice.v0001.model import InnvoiceData
from deterministic_parser.schemas.invoice.innvoice.v0001.notes import find_notes, read_notes
from deterministic_parser.schemas.invoice.innvoice.v0001.parties import list_labels
from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import ABOVE_FOOT, find_foot, find_top
from deterministic_parser.schemas.invoice.innvoice.v0001.table import find_body
from deterministic_parser.schemas.invoice.innvoice.v0001.top import read_top

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import Top
    from deterministic_parser.schemas.invoice.innvoice.v0001.table import Body

# The program behind the layout uses a library that hides this below the last page of each file.
HIDDEN = "Powered by TCPDF (www.tcpdf.org)"


def read(document: Document) -> None:
    """Finds all parts first, because their labels together tell whether the language is known."""
    feet = [foot for page in document.pages if (foot := find_foot(page))]
    if len(feet) != len(document.pages):
        message = "A page has no page number at the bottom"
        raise SchemaError(message)
    top = find_top(document.pages[0])
    parts = (top.rest, *document.pages[1:])
    body = find_body([part.within(bottom=ABOVE_FOOT) for part in parts])
    claims = Claims(document, _list_labels(document, top, body))
    document.invisible_text("program_mark", HIDDEN)
    kind = read_top(claims, top, feet)
    notes = find_notes(document, body)
    if read_amounts(claims, body, notes.meanings):
        own_number = top.number.text if kind == "proforma" and top.number else None
        read_notes(claims, notes, own_number)


def _list_labels(document: Document, top: Top, body: Body) -> Iterator[Text]:
    """Lists all texts that can be labels. The notes are free text, in which "Proforma:" is no sign of a language."""
    yield document.pages[0].pick(top.title)
    yield from filter(None, (top.number_label, *top.term_labels))
    yield from list_labels(top)
    yield from body.list_labels()


SCHEMA = Schema(model=InnvoiceData, read=read, labels=LABELS)
