"""Reads the invoices of the online invoicing program of a tax authority, in any language.

From top to bottom: the title with the numbers at the right, the seller and the buyer side by side, two rows of terms,
the items, which can go on on the next pages, and a summary of the amounts. The top and the last line are on every page.

The originals are in another language than the samples. So the schema finds everything by its place and its form first,
and then asks whether the language is known. If it is, each label must have a known wording. If it is not, the order,
the forms of the numbers and the dates, and the sums must tell what each text is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.nav_online.v0001.amounts import Notation
from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.nav_online.v0001.model import NavOnlineData
from deterministic_parser.schemas.invoice.nav_online.v0001.parties import read_buyer, read_seller
from deterministic_parser.schemas.invoice.nav_online.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.nav_online.v0001.reading import read_body
from deterministic_parser.schemas.invoice.nav_online.v0001.repeated import read_repeated
from deterministic_parser.schemas.invoice.nav_online.v0001.terms import read_terms
from deterministic_parser.schemas.invoice.nav_online.v0001.top import check_kind, read_original_number, read_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds all parts first, because their labels together tell whether the language is known."""
    parts = find_parts(document.pages)
    claims = Claims(document, parts.list_labels())
    kind = read_top(claims, parts.top)
    read_repeated(claims, parts.sheets)
    if parts.seller:
        read_seller(claims, parts.seller)
    if parts.buyer:
        read_buyer(claims, parts.buyer)
    total = None
    if parts.terms:
        read_terms(claims, parts.terms)
        currency = parts.terms.currency_code
        total = read_body(claims, parts.body, Notation(currency)) if currency else None
    read_original_number(claims, parts.top, total)
    if kind and total is not None:
        check_kind(document, parts.top, kind, total)


SCHEMA = Schema(model=NavOnlineData, read=read, labels=LABELS)
