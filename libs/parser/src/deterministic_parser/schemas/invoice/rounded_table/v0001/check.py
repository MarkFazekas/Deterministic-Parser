"""Recognises the invoices by the headers of the table, whose edges are always the same."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import find_header

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a table with the columns and the width of the layout."""
    return find_header(first_page) is not None
