"""Reads what is below the header of the table."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.digistore24.v0001.closing import read_closing
from deterministic_parser.schemas.invoice.digistore24.v0001.discount import read_discount
from deterministic_parser.schemas.invoice.digistore24.v0001.items import find_rows, read_items
from deterministic_parser.schemas.invoice.digistore24.v0001.totals import (
    find_first_total,
    find_totals,
    read_totals,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.table import Table
    from deterministic_parser.schemas.invoice.digistore24.v0001.totals import TotalRows


def read_below(document: Document, table: Table, lines: Sequence[Text]) -> TotalRows:
    """Reads the rows of the table and what is below it, and returns the totals."""
    start = find_first_total(table.frame, lines)
    row_lines = lines[:start]
    above = row_lines[-1] if row_lines else table.header
    totals = find_totals(table.frame, above, lines[start:])
    rows = find_rows(table, row_lines)
    items = read_items(document, table, rows.items, totals.currency)
    discount = read_discount(document, rows.discount, items, totals.currency)
    read_totals(document, totals, items, discount)
    closing = lines[start + totals.line_count :]
    read_closing(document, table.frame, totals.last_line, closing)
    return totals
