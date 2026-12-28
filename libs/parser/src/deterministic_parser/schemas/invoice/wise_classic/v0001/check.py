"""Recognises the invoices of Wise Classic, the Word file that Wise offers."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.wise_classic.v0001.header import find_header

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

BUYER = "BILLED TO"


def check(first_page: Text) -> bool:
    """Looks for the label of the buyer on a line of its own, or in another language for the header of the table.

    A long address moves the table to the next page, so its header alone is not enough.
    """
    has_buyer = any(line.text == BUYER for line in first_page.lines)
    return has_buyer or find_header(first_page) is not None
