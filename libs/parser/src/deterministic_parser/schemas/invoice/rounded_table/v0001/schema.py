"""Reads the invoices and credit invoices with a table that has round corners.

From top to bottom: the title, the buyer, the recipient and the details of the order side by side, a table with the VAT of
each item, three totals, and three columns about the seller. The table can go on on the next pages, below a repeated
header, and what is below it can move to a new page.

All distances in the layout are fixed. So a line that comes between two parts moves the next one, or stands too near.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.rounded_table.v0001.below import read_amounts
from deterministic_parser.schemas.invoice.rounded_table.v0001.footer import read_footer
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import find_header
from deterministic_parser.schemas.invoice.rounded_table.v0001.items import claim_headers
from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.rounded_table.v0001.model import RoundedTableData
from deterministic_parser.schemas.invoice.rounded_table.v0001.table import find_table
from deterministic_parser.schemas.invoice.rounded_table.v0001.top import read_top
from deterministic_parser.schemas.invoice.rounded_table.v0001.totals import (
    find_total_notation,
    find_totals,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds all amounts before it reads one, because only together they say what a point means."""
    header = find_header(document.pages[0])
    if header is None:
        return
    kind = read_top(document, header)
    table = find_table(document, header)
    claim_headers(document, table)
    totals = find_totals(table)
    notation = find_total_notation(table, totals) if totals else None
    if totals is None or notation is None:
        return
    page = table.totals[0].page
    derive_currency(document, notation.symbol, page)
    read_amounts(document, table, totals, notation, kind)
    read_footer(document, table.totals[-1], table.rest)


SCHEMA = Schema(model=RoundedTableData, read=read, labels=LABELS)
