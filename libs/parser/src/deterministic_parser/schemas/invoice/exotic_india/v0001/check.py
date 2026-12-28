"""Recognises the invoices by the places and the sizes of the title and the first heading, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import find_start

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a title in the middle, and for a heading at the right distance to the left of it."""
    return find_start(first_page) is not None
