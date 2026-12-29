"""Recognises the invoices by the columns of the table and by the title above it, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import find_frame, find_header
from deterministic_parser.schemas.invoice.woocommerce.v0001.title import find_title

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a line with three texts at the places of the columns, and for one line in large letters."""
    header = find_header(first_page)
    frame = find_frame(header) if header else None
    if header is None or frame is None:
        return False
    return find_title(frame, first_page.within(bottom=header.top)) is not None
