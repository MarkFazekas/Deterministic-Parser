"""Claims the top of the pages behind the first one, which repeats parts of it."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001.parties import repeat_parties
from deterministic_parser.schemas.invoice.yettel.v0001.terms import repeat_terms
from deterministic_parser.schemas.invoice.yettel.v0001.title import claim_appendix_title

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims


def repeat_heads(claims: Claims) -> None:
    """Claims the top of each page, which repeats the parties and three terms of the first one."""
    first, *others = claims.document.pages
    for page in others:
        claim_appendix_title(claims, page)
        repeat_parties(claims, first, page)
        repeat_terms(claims, first, page)
