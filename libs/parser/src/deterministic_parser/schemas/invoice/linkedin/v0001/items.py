"""Reads the rows of the table: the items, and the discount as the last one."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import find_mistakes, parse_number
from deterministic_parser.schemas.invoice.linkedin.v0001.columns import claim_headers
from deterministic_parser.schemas.sums import ItemAmounts

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.linkedin.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.linkedin.v0001.table import Row, RowFinder

NO_NUMBER = "-"
# The five rows of the totals and the tax rate.
AMOUNT_COUNT = 6


def read_table(document: Document, finder: RowFinder, currency: Currency, amounts: Mapping[str, Decimal]) -> None:
    """Reads the rows, and checks whether the amounts add up if all of them are read."""
    claim_headers(document, [part.headers for part in finder.parts])
    items = _read_rows(document, finder.rows, currency)
    are_read = len(items) == len(finder.rows)
    if not are_read or len(amounts) != AMOUNT_COUNT:
        return
    for mistake in find_mistakes(items, amounts, currency.decimals):
        document.warn("amounts_do_not_add_up", mistake)


def _read_rows(document: Document, rows: Sequence[Row], currency: Currency) -> list[ItemAmounts]:
    """Reads the rows, and returns the numbers of those that are read."""
    read = []
    for index, row in enumerate(rows, start=1):
        # Another number would mean that a row is missing.
        is_next = row.numbers.item.text == str(index)
        is_last = index == len(rows)
        read_row = _read_discount if is_last and _is_discount(row) else _read_item
        amounts = read_row(document, row, currency) if is_next else None
        if amounts:
            document.fixed_text(row.numbers.item, str(index))
            read.append(amounts)
    return read


def _is_discount(row: Row) -> bool:
    """Tells whether a row has neither a rate nor a quantity. No known one has details."""
    is_empty = row.numbers.rate.text == row.numbers.quantity.text == NO_NUMBER
    return is_empty and len(row.paragraphs) == 1


def _read_item(document: Document, row: Row, currency: Currency) -> ItemAmounts | None:
    """Reads an item if all of its numbers are clear."""
    _, rate, quantity, price = row.numbers
    unit_cost = currency.parse_rate(rate.text)
    count = parse_number(quantity.text)
    item = ItemAmounts(unit_cost, count, currency.parse(price.text))
    if None in item:
        return None
    name, *details = row.paragraphs
    data = document.data.add_row("items")
    data.read("name", *name)
    data.read("details", *(line for paragraph in details for line in paragraph))
    data.read("rate", rate, convert=currency.parse_rate)
    data.read("quantity", quantity, convert=parse_number)
    data.read("price", price, convert=currency.parse)
    return item


def _read_discount(document: Document, row: Row, currency: Currency) -> ItemAmounts | None:
    """Reads an amount that is taken off."""
    _, rate, quantity, price = row.numbers
    discount = document.data.read("discount", price, convert=currency.parse_discount)
    if discount is None:
        return None
    document.data.read("discount_name", *row.paragraphs[0])
    document.fixed_text(rate, NO_NUMBER)
    document.fixed_text(quantity, NO_NUMBER)
    return ItemAmounts(None, None, discount)
