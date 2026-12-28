"""Reads the items: a name with an amount, and below it details and the quantity."""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.exotic_india.v0001.amounts import parse_money, parse_quantity
from deterministic_parser.schemas.invoice.exotic_india.v0001.labels import QUANTITY, claim_label, has_label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Fields, Text
    from deterministic_parser.schemas.invoice.exotic_india.v0001.rows import Row

# A label in an unknown language, which ends with a colon.
ANY_LABEL = r"^[^:0-9]+:(?=\s)"


class Quantity(NamedTuple):
    """The last line of an item."""

    label: Text | None
    rest: Text | None


def read_items(document: Document, items: Sequence[Row], symbol: str, *, is_foreign: bool) -> None:
    """Reads the items whose amounts have the currency of the total."""
    split = partial(_split_quantity, document, is_foreign=is_foreign)
    quantities = [split(row.last_line) for row in items]
    wordings = {quantity.label.text for quantity in quantities if quantity.label}
    # If the labels differ, one of them is something else.
    is_same = len(wordings) == 1
    claim = partial(claim_label, document, is_foreign=is_foreign)
    for row, quantity in zip(items, quantities, strict=True):
        fields = document.data.add_row("items")
        if _read_texts(fields, row):
            _read_amount(fields, row.amount, symbol)
            if is_same and claim(quantity.label, QUANTITY):
                fields.read("quantity", quantity.rest, convert=parse_quantity)


def _read_texts(fields: Fields, row: Row) -> bool:
    """Reads the name and the details, and tells whether it is clear where they end."""
    details = row.details[:-1]
    if any(map(has_label, (*row.names, *details))):
        return False
    fields.read("name", *row.names)
    fields.read("details", *details)
    return True


def _read_amount(fields: Fields, printed: Text, symbol: str) -> None:
    money = parse_money(printed.text)
    if money and money.symbol == symbol and not money.is_reduction:
        amount = money.amount
        fields.read("amount", printed, convert=lambda _: amount)


def _split_quantity(document: Document, line: Text, *, is_foreign: bool) -> Quantity:
    if is_foreign:
        label = line.search(ANY_LABEL)
        return Quantity(label, line.leave_out(label) if label else None)
    found = document.split_label(line, QUANTITY)
    return Quantity(found.wording, found.rest) if found else Quantity(None, None)
