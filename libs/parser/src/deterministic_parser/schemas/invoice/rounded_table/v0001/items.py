"""Reads the rows of the table."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.rounded_table.v0001 import labels
from deterministic_parser.schemas.invoice.rounded_table.v0001.amounts import can_be_thousands, parse_quantity
from deterministic_parser.schemas.invoice.rounded_table.v0001.sum_check import ItemNumbers
from deterministic_parser.schemas.invoice.rounded_table.v0001.table import AMOUNTS
from deterministic_parser.schemas.invoice.rounded_table.v0001.widths import Widths

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.rounded_table.v0001.amounts import Notation
    from deterministic_parser.schemas.invoice.rounded_table.v0001.table import Row, Table

FREE_LABELS = (labels.PRODUCT, labels.QUANTITY)


def claim_headers(document: Document, table: Table) -> None:
    """Claims the headers of the table on each page.

    Nothing but a product and a number of pieces can stand in the first two columns, so their wordings do not matter.
    """
    for header in table.headers:
        columns = zip(header.cells, labels.COLUMNS, strict=True)
        for cell, label in columns:
            claim = document.label_by_place if label in FREE_LABELS else document.label
            claim(cell, label)


def read_items(document: Document, table: Table, notation: Notation) -> list[ItemNumbers] | None:
    """Reads the rows, and returns their numbers if each row was read."""
    widths = Widths(table) if table.rows else None
    numbers = []
    for row in table.rows:
        is_clear = widths and widths.explain(row)
        found = _find_numbers(row, notation) if is_clear else None
        if found:
            _read_row(document, row, notation)
            numbers.append(found)
    return numbers if len(numbers) == len(table.rows) else None


def _find_numbers(row: Row, notation: Notation) -> ItemNumbers | None:
    """Understands the numbers of a row, or returns nothing if one is not certain."""
    quantity = parse_quantity(row.print_parts("quantity"))
    printed = map(row.print_parts, AMOUNTS)
    amounts = [amount for amount in map(notation.parse, printed) if amount is not None]
    if quantity is None or len(amounts) != len(AMOUNTS):
        return None
    price, tax, total = amounts
    numbers = ItemNumbers(quantity, price, tax, total)
    # Only the other numbers can tell that "1.125" is not 1125.
    is_proved = price != 0 and numbers.is_total_right(notation.decimals)
    return numbers if is_proved or not can_be_thousands(quantity) else None


def _read_row(document: Document, row: Row, notation: Notation) -> None:
    item = document.data.add_row("items")
    item.read("description", *row.list_parts("description"))
    item.read("quantity", *row.list_parts("quantity"), convert=parse_quantity)
    for name in AMOUNTS:
        item.read(name, *row.list_parts(name), convert=notation.parse)
