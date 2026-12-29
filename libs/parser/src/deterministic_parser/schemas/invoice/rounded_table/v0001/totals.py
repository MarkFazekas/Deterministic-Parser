"""Reads the three rows below the items."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.rounded_table.v0001 import labels
from deterministic_parser.schemas.invoice.rounded_table.v0001.amounts import find_notation, parse_percentage
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import end_at, follows, is_block, is_text, start_at
from deterministic_parser.schemas.invoice.rounded_table.v0001.sum_check import TotalNumbers, take_percent
from deterministic_parser.schemas.invoice.rounded_table.v0001.table import TOTALS_INDENT

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.amounts import Notation
    from deterministic_parser.schemas.invoice.rounded_table.v0001.table import Table

TOTAL_INDENT = 6
RIGHT = 552
ROW = 24.4
# How much lower than its label an amount stands.
AMOUNT_BELOW = 1.8
PLACES = ((TOTALS_INDENT, AMOUNT_BELOW), (TOTALS_INDENT, 0), (TOTAL_INDENT, AMOUNT_BELOW))
# A label and an amount in each row.
CELL_COUNTS = (2, 2, 2)


class TotalRow(NamedTuple):
    """A label and its amount."""

    label: Text
    amount: Text

    def is_in_place(self, left: float, distance: float) -> bool:
        """Tells whether the label is at its edge, and the amount at a distance below the top of the label."""
        label, amount = self
        are_texts = is_text(label) and is_text(amount)
        are_aligned = start_at([label], left) and end_at([amount], RIGHT)
        return are_texts and are_aligned and follows(label, amount, distance)


class Totals(NamedTuple):
    """The three rows."""

    without_tax: TotalRow
    tax: TotalRow
    with_tax: TotalRow


def find_totals(table: Table) -> Totals | None:
    """Finds the rows, if each stands where it must be."""
    cells = [line.cells for line in table.totals]
    if tuple(map(len, cells)) != CELL_COUNTS:
        return None
    rows = [TotalRow(*pair) for pair in cells]
    quantity = table.headers[0].cells[1]
    return Totals(*rows) if _are_in_place(rows, quantity) else None


def _are_in_place(rows: list[TotalRow], quantity: Text) -> bool:
    are_below = is_block([row.label for row in rows], ROW)
    for row, place in zip(rows, PLACES, strict=True):
        indent, distance = place
        if not row.is_in_place(quantity.left + indent, distance):
            return False
    return are_below


def find_total_notation(table: Table, totals: Totals) -> Notation | None:
    """Finds out how all amounts are printed."""
    first, second, last = (row.amount.text for row in totals)
    return find_notation(last, (first, second, *table.list_amounts()))


def read_totals(document: Document, totals: Totals, notation: Notation) -> TotalNumbers | None:
    """Reads the rows, whose labels must be known, because another one would mean another amount."""
    parse = notation.parse
    found = document.split_label(totals.tax.label, labels.VAT)
    if found is None:
        return None
    first_label, first_amount = totals.without_tax
    last_label, last_amount = totals.with_tax
    rate = document.data.read("tax_rate", found.rest, convert=parse_percentage)
    if not document.label(last_label, labels.TOTAL_WITH_VAT) or rate is None:
        return None
    document.label(found.wording, labels.VAT)
    document.label(first_label, labels.TOTAL_WITHOUT_VAT)
    without_tax = document.data.read("total_excluding_tax", first_amount, convert=parse)
    tax = document.data.read("tax", totals.tax.amount, convert=parse)
    total = document.data.read("total", last_amount, convert=parse)
    if without_tax is None or tax is None or total is None:
        return None
    return TotalNumbers(without_tax, take_percent(rate), tax, total)
