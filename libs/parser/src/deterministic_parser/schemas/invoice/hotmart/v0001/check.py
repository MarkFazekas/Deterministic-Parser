"""Recognises the invoices by the places and the sizes of the title and two labels, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.hotmart.v0001.frame import find_heading

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a title, and for two labels of the right sizes at the right places below it."""
    return find_heading(first_page) is not None
