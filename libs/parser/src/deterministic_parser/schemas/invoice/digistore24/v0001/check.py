"""Recognises the invoices by the places and the sizes of the title and the page number, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.digistore24.v0001.frame import find_heading

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a page number, and for a title at the right distance from it."""
    return find_heading(first_page) is not None
