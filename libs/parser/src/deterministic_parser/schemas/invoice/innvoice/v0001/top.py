"""Reads what stands above the table on the first page, and the last line of each page."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.innvoice.v0001.parties import read_parties
from deterministic_parser.schemas.invoice.innvoice.v0001.terms import read_terms
from deterministic_parser.schemas.invoice.innvoice.v0001.title import (
    check_kind,
    read_feet,
    read_number,
    read_title,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import Foot, Top


def read_top(claims: Claims, top: Top, feet: Sequence[Foot]) -> str | None:
    """Reads all of it and returns the kind of the document."""
    kind = read_title(claims.document, top.title)
    read_number(claims, top, feet)
    read_feet(claims, feet)
    read_parties(claims, top)
    read_terms(claims, top)
    check_kind(claims.document, top, kind)
    return kind
