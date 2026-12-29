"""Reads the items, whose numbers have to be clear."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.terms_and_notes.v0001.amounts import parse_number
from deterministic_parser.schemas.sums import ItemAmounts

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.table import Row


def read_items(document: Document, rows: Iterable[Row], currency: Currency) -> list[ItemAmounts]:
    """Reads the items, and returns the numbers of those that are read."""
    items = [_read_row(document, row, currency) for row in rows]
    return list(filter(None, items))


def _read_row(document: Document, row: Row, currency: Currency) -> ItemAmounts | None:
    """Reads an item if all of its numbers are clear."""
    price, quantity, subtotal = row.numbers
    item = ItemAmounts(
        currency.parse_price(price.text),
        parse_number(quantity.text),
        currency.parse(subtotal.text),
    )
    # If the price nearly touches the quantity, the product has to prove where the one ends.
    is_clear = row.numbers.is_clear or item.is_product(currency.decimals)
    if None in item or not is_clear:
        return None
    data = document.data.add_row("items")
    data.read("name", *row.names)
    data.read("price", price, convert=currency.parse_price)
    data.read("quantity", quantity, convert=parse_number)
    data.read("subtotal", subtotal, convert=currency.parse)
    return item
