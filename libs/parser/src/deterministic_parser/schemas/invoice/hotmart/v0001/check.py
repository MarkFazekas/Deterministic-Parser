"""Recognises the invoices by the places and the sizes of the title and the first label, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.hotmart.v0001.frame import find_heading

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a title, and for a label of the right size at the right distance below it."""
    return find_heading(first_page) is not None
