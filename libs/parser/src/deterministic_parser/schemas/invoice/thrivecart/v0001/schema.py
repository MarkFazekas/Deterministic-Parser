"""Reads the invoices that the platform ThriveCart makes for its sellers.

From top to bottom: the seller, the number and the buyer in two columns beside the total, a table with an amount for each
item, the totals, and the contact of the seller. The table can go on on the next pages, below a repeated header. The
totals and what is below them are never broken, so each of the two can start a page.

All distances in the layout are fixed. So a line that comes between two parts moves the next one, or stands too near.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.thrivecart.v0001.below import read_table
from deterministic_parser.schemas.invoice.thrivecart.v0001.closing import claim_page_numbers
from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import find_frame, find_header
from deterministic_parser.schemas.invoice.thrivecart.v0001.header import read_header
from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.thrivecart.v0001.model import ThriveCartData
from deterministic_parser.schemas.invoice.thrivecart.v0001.table import claim_headers, find_table
from deterministic_parser.schemas.invoice.thrivecart.v0001.top import find_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds the edges of the content by the headers of the table, and reads the invoice from top to bottom."""
    first_page = document.pages[0]
    header = find_header(first_page)
    frame = find_frame(header) if header else None
    if header is None or frame is None:
        return
    top = find_top(frame, header, first_page)
    numbers = claim_page_numbers(document, frame)
    # Without the right numbers, a page can be missing.
    headline = read_header(document, frame, top) if numbers and top else None
    if headline:
        table = find_table(document, frame, header, numbers)
        claim_headers(document, table)
        read_table(document, frame, table, headline)


SCHEMA = Schema(model=ThriveCartData, read=read, labels=LABELS)
