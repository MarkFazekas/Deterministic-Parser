"""Reads the invoices of an invoicing program, in any language.

From top to bottom: the title, a box for the seller and one for the buyer, a row with the payment method, the dates and
the number, the items, a total for each VAT rate, those of the invoice, the amount payable and a note.

The originals are in another language than the samples. So the schema finds everything by its place and its form first,
and then asks whether the language is known. If it is, each label must have a known wording. If it is not, the place,
the forms of the values and the sums must tell what each text is.

No original has a second page, a second item or a text that goes on on the next line. How these look is known from the
samples only, so what differs from them stays a leftover.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.tensoft.v0001.amounts import read_amounts
from deterministic_parser.schemas.invoice.tensoft.v0001.claims import Claims
from deterministic_parser.schemas.invoice.tensoft.v0001.closing import read_note, warn_about_missing
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.tensoft.v0001.model import TensoftData
from deterministic_parser.schemas.invoice.tensoft.v0001.parties import read_parties
from deterministic_parser.schemas.invoice.tensoft.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.tensoft.v0001.top import read_feet, read_terms, read_title

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds all parts first, because their labels together tell whether the language is known."""
    parts = find_parts(document.pages)
    sheets, body = parts.sheets, parts.body
    claims = Claims(document, parts.list_labels())
    read_title(document, parts.title)
    read_parties(claims, parts.boxes)
    read_terms(claims, sheets)
    read_feet(document, sheets)
    are_read = read_amounts(claims, sheets, body)
    if are_read and body.closing:
        read_note(claims, body.closing)
    warn_about_missing(claims, parts.boxes, sheets[0].terms, body)


SCHEMA = Schema(model=TensoftData, read=read, labels=LABELS)
