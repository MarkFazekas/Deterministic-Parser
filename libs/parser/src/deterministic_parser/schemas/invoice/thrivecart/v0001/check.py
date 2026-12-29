"""Recognises the invoices by the headers of the table and by the total above it."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import find_frame, find_header

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a table of the usual width, and for a total with the code of its currency."""
    header = find_header(first_page)
    if header is None or find_frame(header) is None:
        return False
    above = first_page.within(bottom=header.top)
    return above.search(r"(?m)^(?:.*\s)?Total \([A-Z]{3}\)$") is not None
