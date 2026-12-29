"""Finds and reads the five rows below the table, which every invoice has."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import find_currency, parse_percentage
from deterministic_parser.schemas.invoice.linkedin.v0001.frame import is_below, is_near, is_text
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import BALANCE, PAYMENT, SUBTOTAL, TOTAL, VAT

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import Amounts, Currency

LABELS = (SUBTOTAL, VAT, TOTAL, PAYMENT, BALANCE)
FIELDS = ("subtotal", "tax", "total", "amount_paid", "balance")
TAX_ROW = 1
TOTAL_ROW = 2
RIGHT = 584.25
# The distances between the rows. There is a line above the payment.
DISTANCES = (23.5, 23.5, 33.4, 23.5)


class TotalRow(NamedTuple):
    """The label and the amount."""

    label: Text
    amount: Text


def find_totals(bodies: Iterable[Text]) -> list[TotalRow]:
    """Finds the rows by the label of the first one."""
    for body in bodies:
        rows = list(filter(None, map(_split_row, body.lines)))
        starts = [SUBTOTAL.is_known(row.label.text) for row in rows]
        first = starts.index(True) if any(starts) else 0
        found = rows[first : first + len(LABELS)]
        if any(starts) and _are_placed(found):
            return found
    message = "The invoice has no five rows with its totals"
    raise SchemaError(message)


def _split_row(line: Text) -> TotalRow | None:
    cells = line.cells
    if len(cells) != len(TotalRow._fields):
        return None
    row = TotalRow(*cells)
    are_texts = all(is_text(cell, cell.left) for cell in cells)
    return row if are_texts and is_near(row.amount.right, RIGHT) else None


def _are_placed(rows: Sequence[TotalRow]) -> bool:
    """Tells whether all rows stand below each other at their distances."""
    labels = [row.label for row in rows]
    left = labels[0].left
    are_aligned = [is_near(label.left, left) for label in labels]
    if len(rows) != len(LABELS) or not all(are_aligned):
        return False
    pairs = zip(pairwise(labels), DISTANCES, strict=True)
    return all(is_below(*pair, distance) for pair, distance in pairs)


def read_totals(document: Document, rows: Sequence[TotalRow]) -> tuple[Currency | None, Amounts]:
    """Reads the rows if all have their labels, and all amounts the currency of the total."""
    currency = find_currency(rows[TOTAL_ROW].amount.text)
    tax = document.split_label(rows[TAX_ROW].label, VAT)
    if currency is None or tax is None or not tax.rest:
        return None, {}
    wordings = [row.label for row in rows]
    wordings[TAX_ROW] = tax.wording
    texts = [wording.text for wording in wordings]
    if not all(map(Label.is_known, LABELS, texts, strict=True)):
        return None, {}
    document.data.derive("currency", currency.code)
    amounts = {"tax_rate": document.data.read("tax_rate", tax.rest, convert=parse_percentage)}
    for index, field in enumerate(FIELDS):
        amount = rows[index].amount
        amounts[field] = document.data.read(field, amount, convert=currency.parse)
        document.label(wordings[index], LABELS[index])
    return currency, _drop_empty(amounts)


def _drop_empty(amounts: Mapping[str, Decimal | None]) -> Amounts:
    return {name: amount for name, amount in amounts.items() if amount is not None}
