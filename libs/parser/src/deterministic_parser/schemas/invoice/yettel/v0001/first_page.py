"""Reads everything on the first page but the table of the amounts."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001.amounts import read_total
from deterministic_parser.schemas.invoice.yettel.v0001.notes import read_notes, read_surroundings
from deterministic_parser.schemas.invoice.yettel.v0001.parties import get_seller, read_parties
from deterministic_parser.schemas.invoice.yettel.v0001.qr_code import claim_qr_code
from deterministic_parser.schemas.invoice.yettel.v0001.terms import read_terms
from deterministic_parser.schemas.invoice.yettel.v0001.title import read_copy_note, read_title

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.frame import Band


def read_first_page(claims: Claims, band: Band) -> None:
    """Reads the texts around the table, and warns if one is missing that is always there."""
    document = claims.document
    read_title(claims)
    read_copy_note(claims)
    terms = read_terms(claims, get_seller(document.pages[0]))
    missing = [*read_parties(claims), *terms, *read_notes(claims)]
    if missing:
        document.warn("part_missing", f"The first page has no value for: {', '.join(missing)}.", 1)
    read_total(claims, band)
    read_surroundings(claims)
    claim_qr_code(document)
