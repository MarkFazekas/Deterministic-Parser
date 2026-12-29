"""Reads all amounts, and reports what a user has to check."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.rounded_table.v0001.items import read_items
from deterministic_parser.schemas.invoice.rounded_table.v0001.sum_check import find_mismatches
from deterministic_parser.schemas.invoice.rounded_table.v0001.top import CREDIT_NOTE
from deterministic_parser.schemas.invoice.rounded_table.v0001.totals import read_totals

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.rounded_table.v0001.amounts import Notation
    from deterministic_parser.schemas.invoice.rounded_table.v0001.table import Table
    from deterministic_parser.schemas.invoice.rounded_table.v0001.totals import Totals


def read_amounts(document: Document, table: Table, totals: Totals, notation: Notation, kind: str | None) -> None:
    """Reads the items and the totals, and reports what a user has to check."""
    items = read_items(document, table, notation)
    numbers = read_totals(document, totals, notation)
    if items is None or numbers is None:
        return
    totals_text = (row.amount.text for row in totals)
    printed = (*table.list_amounts(), *totals_text)
    if notation.is_doubtful and "." in "".join(printed):
        message = "The amounts have no decimals, so each point in them is taken for a sign between thousands."
        document.warn("whole_amounts", message)
    # The layout prints the amounts of a credit invoice with a minus, and those of an invoice without one.
    is_negative = numbers.with_tax < 0
    if numbers.with_tax and is_negative != (kind == CREDIT_NOTE):
        document.warn("unusual_sign", "The sign of the total does not fit the title of the document.")
    for mismatch in find_mismatches(items, numbers, notation.decimals):
        document.warn(mismatch.code, mismatch.message)
