"""Recognises the invoices by the sizes and the places of the title and the headers, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.shift_network.v0001.frame import find_heading

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a title right above a line of labels, and for a table with four columns below them."""
    return find_heading(first_page) is not None
