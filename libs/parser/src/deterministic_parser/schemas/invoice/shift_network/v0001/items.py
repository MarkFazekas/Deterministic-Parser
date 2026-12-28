"""Reads the purchases, which may continue on the next pages."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.shift_network.v0001.amounts import parse_amount, parse_number
from deterministic_parser.schemas.sums import ItemAmounts, count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.rows import Currency
    from deterministic_parser.schemas.invoice.shift_network.v0001.table import Item, Table

# With a point before three digits, nobody knows whether they are thousands.
DOUBTFUL_DECIMALS = 3


def find_items(table: Table, lines: Sequence[Text]) -> list[Item]:
    """Puts the lines of each item together. A line that is not certain is left out."""
    items: list[Item] = []
    for line in lines:
        item = table.cut_item(line)
        if item:
            items.append(item)
        elif items and _continues(table, items[-1], line):
            items[-1].descriptions.append(line)
    if items:
        table.drop_doubtful_lines(items)
    # If the columns are not clear, no line of them is certain.
    are_clear = bool(items) and table.has_clear_columns(items)
    return items if are_clear else []


def understand_items(items: Sequence[Item], currency: Currency) -> list[ItemAmounts | None]:
    """Understands the numbers of each item, as far as they are certain."""
    return [_understand(item, currency) for item in items]


def read_items(document: Document, items: Sequence[Item], amounts: Sequence[ItemAmounts | None]) -> None:
    """Reads the items, and the numbers of those that were understood."""
    for item, numbers in zip(items, amounts, strict=True):
        row = document.data.add_row("items")
        row.read("description", *item.descriptions)
        if numbers:
            row.read("quantity", item.quantity, convert=parse_number)
            row.read("unit_price", item.unit_price.text, convert=parse_amount)
            row.read("total", item.total.text, convert=parse_amount)


def _continues(table: Table, item: Item, line: Text) -> bool:
    """Tells whether a line continues the description of the item above it."""
    return table.frame.is_single(line) and bool(item.descriptions[0])


def _understand(item: Item, currency: Currency) -> ItemAmounts | None:
    """Understands the numbers of an item, if all of them are certain."""
    quantity = parse_number(item.quantity.text)
    unit_price = item.unit_price.money
    total = item.total.money
    if not currency.fits(total) or not currency.fits_price(unit_price):
        return None
    amounts = ItemAmounts(unit_price.amount, quantity, total.amount)
    doubtful = {count_decimals(quantity)}
    # Every amount in such a currency has three decimals.
    if currency.decimals != DOUBTFUL_DECIMALS:
        doubtful.add(unit_price.decimals)
    # Doubtful numbers are clear only if they agree with each other.
    is_clear = DOUBTFUL_DECIMALS not in doubtful or amounts.is_product(currency.decimals)
    return amounts if is_clear else None
