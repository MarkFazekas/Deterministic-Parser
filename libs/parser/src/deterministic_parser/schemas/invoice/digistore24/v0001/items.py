"""Reads the items, which may continue on the next pages, and finds the discount below them."""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import count_usual_decimals
from deterministic_parser.schemas.invoice.digistore24.v0001.amounts import (
    parse_money,
    parse_number,
    parse_price,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import LINE, ROW_TOP, is_near
from deterministic_parser.schemas.invoice.digistore24.v0001.table import (
    NUMBERS,
    TOTAL_PRICE,
    UNIT_PRICE,
)
from deterministic_parser.schemas.sums import ItemAmounts, count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.digistore24.v0001.table import Row, Table

# In units of the usual font size.
# A product number that is longer than this goes on in the next line.
PRODUCT_WIDTH = 9.8
# A number is broken only if it is longer than its column. Every line but the last one is as wide as this.
FULL_LINE = 8.4
# From a currency code that stands alone above its number: the two together are wider than the column.
CODE_WIDTH = 2.4
# With a point before three digits, nobody knows whether they are thousands.
DOUBTFUL_DECIMALS = 3
# The last lines of a description may have less space than its column.
SPACE_LEFT = 0.5
CURRENCY_CODE = r"^[A-Z]{3}(?=\s|$)"


class Item(NamedTuple):
    """The lines of an item."""

    products: list[Text]
    descriptions: list[Text]
    numbers: dict[str, list[Text]]

    @property
    def is_broken(self) -> bool:
        """Tells whether a number takes several lines."""
        line_counts = map(len, self.numbers.values())
        return max(line_counts) > 1

    def add(self, row: Row) -> None:
        """Adds the next line."""
        self.products.append(row.product)
        self.descriptions.append(row.description)
        for name, number in row.numbers.items():
            self.numbers[name].append(number)


class Rows(NamedTuple):
    """The rows of the table."""

    items: list[Item]
    discount: list[Row]


def find_rows(table: Table, lines: Sequence[Text]) -> Rows:
    """Puts the lines of each row together. A line that is not certain is left out."""
    rows = Rows([], [])
    above = table.header
    for line in lines:
        row = table.split(line)
        if row and _is_discount(row) and _follows_space(table.frame, above, line):
            rows.discount.append(row)
        elif row and not row.has_label and table.frame.follows(above, line, LINE):
            _add_next(table, rows, row)
        above = line
    return rows


def read_items(document: Document, table: Table, items: Sequence[Item], currency: str) -> list[ItemAmounts]:
    """Reads the items, and returns the amounts of those that are clear."""
    amounts = [_read_item(document, table, item, currency) for item in items]
    return list(filter(None, amounts))


def _follows_space(frame: Frame, above: Text, line: Text) -> bool:
    """Tells whether one empty line is above a row, also below a repeated header."""
    if line.page == above.page:
        return frame.follows(above, line, 2 * LINE)
    if line.page != above.page + 1:
        return False
    return is_near(line.top / frame.unit, (ROW_TOP + LINE,))


def _add_next(table: Table, rows: Rows, row: Row) -> None:
    """Adds a line without a space above it: it starts an item, or continues what is above it."""
    if rows.discount:
        if _continues_code(table, rows.discount, row):
            rows.discount.append(row)
    elif _is_first_line(row):
        item = Item([], [], {name: [] for name in NUMBERS})
        item.add(row)
        rows.items.append(item)
    elif rows.items and _continues_item(table, rows.items[-1], row):
        rows.items[-1].add(row)


def _is_first_line(row: Row) -> bool:
    """Tells whether a line starts an item: it always has all numbers, and both amounts start with a currency code."""
    if len(row.numbers) != len(NUMBERS):
        return False
    amounts = (row.numbers[UNIT_PRICE], row.numbers[TOTAL_PRICE])
    return all(amount.search(CURRENCY_CODE) for amount in amounts)


def _is_discount(row: Row) -> bool:
    has_amount = TOTAL_PRICE in row.numbers and UNIT_PRICE not in row.numbers
    return has_amount and bool(row.description) and not row.product


def _continues_code(table: Table, rows: Sequence[Row], row: Row) -> bool:
    """Tells whether a line continues a long code, which may use the space of the unit price too."""
    before = rows[-1].description
    if row.numbers or row.product or row.description.page != before.page:
        return False
    width = (table.ends[UNIT_PRICE] - table.start) / table.frame.unit
    return table.frame.is_wrapped(before, row.description, width - SPACE_LEFT)


def _continues_item(table: Table, item: Item, row: Row) -> bool:
    """Tells whether a line continues each column of an item that it uses.

    A description can have several lines. A product number goes on only if it had no space for its next part.
    """
    line_number = len(item.descriptions)
    line_counts = {len(item.numbers[name]) for name in row.numbers}
    if line_counts - {line_number}:
        return False
    before = item.products[-1]
    if not row.product:
        return True
    return bool(before) and table.frame.is_wrapped(before, row.product, PRODUCT_WIDTH)


def _read_item(document: Document, table: Table, item: Item, currency: str) -> ItemAmounts | None:
    row = document.data.add_row("items")
    row.read("product_number", *item.products)
    row.read("description", *item.descriptions)
    amounts = _understand(table, item, currency)
    if amounts:
        for name, number in zip(NUMBERS, amounts, strict=True):
            convert = partial(_replace, number=number)
            row.read(name, *item.numbers[name], convert=convert)
    return amounts


def _understand(table: Table, item: Item, currency: str) -> ItemAmounts | None:
    """Understands the numbers of an item, if all of them are certain."""
    texts = [_join(table.frame, item.numbers[name]) for name in NUMBERS]
    unit_price = parse_price(texts[0])
    quantity = parse_number(texts[1])
    total = parse_money(texts[2])
    if unit_price is None or quantity is None or total is None:
        return None
    if {unit_price.currency, total.currency} != {currency}:
        return None
    amounts = ItemAmounts(unit_price.amount, quantity, total.amount)
    decimals = count_usual_decimals(currency)
    if item.is_broken or _is_doubtful(unit_price.amount, quantity, decimals):
        # Then the numbers are clear only if they agree with each other.
        return amounts if amounts.is_product(decimals) else None
    return amounts


def _join(frame: Frame, lines: Sequence[Text]) -> str:
    """Joins a number that was too long for its column, or returns nothing if a line had space for the next one."""
    texts = [line.text for line in lines]
    widths = [frame.measure_width(line) for line in lines]
    if len(texts) > 1 and texts[0].isalpha():
        texts[0] = f"{texts[0]} "
        widths[0] = CODE_WIDTH + widths[1]
    *full_widths, _ = widths
    has_space = any(width < FULL_LINE for width in full_widths)
    return "" if has_space else "".join(texts)


def _is_doubtful(unit_price: Decimal, quantity: Decimal, decimals: int) -> bool:
    """Tells whether a point before three digits may separate thousands."""
    if count_decimals(quantity) == DOUBTFUL_DECIMALS:
        return True
    if decimals == DOUBTFUL_DECIMALS:
        return False
    return count_decimals(unit_price) == DOUBTFUL_DECIMALS


def _replace(_: str, number: Decimal | None) -> Decimal | None:
    return number
