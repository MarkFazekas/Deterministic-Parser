"""Reads the invoices and credit notes that Digistore24 makes for its sellers.

From top to bottom: the seller and the buyer, the title with the numbers of the document, a table with a discount that
may continue on the next pages, three totals, and notes. Each page ends with details of the seller and its number.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.digistore24.v0001.closing import CLOSING_LABELS, read_closing
from deterministic_parser.schemas.invoice.digistore24.v0001.discount import DISCOUNT, read_discount
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import find_heading
from deterministic_parser.schemas.invoice.digistore24.v0001.furniture import read_furniture
from deterministic_parser.schemas.invoice.digistore24.v0001.items import find_rows, read_items
from deterministic_parser.schemas.invoice.digistore24.v0001.model import Digistore24Data
from deterministic_parser.schemas.invoice.digistore24.v0001.table import (
    COLUMNS,
    Table,
    drop_repeated_headers,
    find_header,
    read_header,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.top import (
    TOP_LABELS,
    read_numbers,
    read_parties,
    read_title,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.totals import (
    TOTAL_LABELS,
    find_first_total,
    find_totals,
    read_totals,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Heading


def read(document: Document) -> None:
    """Reads the invoice from top to bottom."""
    heading = find_heading(document.pages[0])
    if heading is None:
        message = "The title is not on the first page"
        raise SchemaError(message)
    lines = read_furniture(document, heading.frame)
    header = find_header(heading.frame, lines)
    _read_top(document, heading, lines[:header])
    table = Table(heading.frame, lines[header])
    read_header(document, table, lines[header - 1])
    below = drop_repeated_headers(document, table, lines[header + 1 :])
    _read_below(document, table, below)


def _read_top(document: Document, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads what is above the table."""
    frame, title = heading
    first_page = [line for line in lines if line.page == title.page]
    above = [line for line in first_page if line.top < title.top]
    read_parties(document, frame, above, title)
    label = read_title(document, title)
    read_numbers(document, frame, lines[len(above) :], label)


def _read_below(document: Document, table: Table, lines: Sequence[Text]) -> None:
    """Reads the rows of the table, and what is below it."""
    start = find_first_total(table.frame, lines)
    row_lines = lines[:start]
    above = row_lines[-1] if row_lines else table.header
    totals = find_totals(table.frame, above, lines[start:])
    rows = find_rows(table, row_lines)
    items = read_items(document, table, rows.items, totals.currency)
    discount = read_discount(document, rows.discount, totals.currency)
    read_totals(document, totals, items, discount)
    closing = lines[start + totals.line_count :]
    read_closing(document, table.frame, totals.last_line, closing)


LABELS = (*TOP_LABELS, *COLUMNS, DISCOUNT, *TOTAL_LABELS, *CLOSING_LABELS)
SCHEMA = Schema(model=Digistore24Data, read=read, labels=LABELS)
