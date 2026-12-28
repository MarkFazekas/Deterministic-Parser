"""Reads the items, which may continue on the next pages below a repeated header."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.stripe.v0001.amounts import parse_number, parse_percentage
from deterministic_parser.schemas.invoice.stripe.v0001.dates import parse_period
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE
from deterministic_parser.schemas.invoice.stripe.v0001.table import parse_mark
from deterministic_parser.schemas.sums import ZERO, ItemAmounts, count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Fields, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.stripe.v0001.header import Sheet
    from deterministic_parser.schemas.invoice.stripe.v0001.table import Row, Table

# In units of the usual font size, from the top of one line to the top of the next.
HEADER_TO_ROW = (2.21, 2.37)
ROW_DISTANCES = (3.67,)
# With a point before three digits, nobody knows whether they are thousands.
DOUBTFUL_DECIMALS = 3


class Item(NamedTuple):
    """The first line of an item, and the other lines of its description."""

    row: Row
    more: list[Text]

    @property
    def description(self) -> list[Text]:
        """All lines of the description; the first one may be empty."""
        lines = [self.row.description, *self.more]
        return [line for line in lines if line]


def find_items(table: Table, sheets: Sequence[Sheet]) -> list[Item]:
    """Puts the lines of each item together. A line that is not certain is left out, and nothing continues it."""
    rows = table.split_lines([line for sheet in sheets for line in sheet.lines])
    items: list[Item] = []
    for sheet in sheets:
        reader = _PageReader(table.frame, sheet.header)
        for line in sheet.lines:
            reader.add(line, rows.get(line))
        items += reader.items
    return items


class _PageReader:
    """Collects the items of one page, line by line."""

    def __init__(self, frame: Frame, header: Text | None) -> None:
        self.items: list[Item] = []
        self._frame = frame
        self._above = header
        self._distances: Sequence[float] = HEADER_TO_ROW
        # Whether a line can continue the item above it.
        self._is_open = False

    def add(self, line: Text, row: Row | None) -> None:
        """Adds the next line; it has no row if a text of it is at no place of the table."""
        if row and row.numbers:
            self._is_open = row.has_all_numbers and self._follows(line, self._distances)
            self.items += [Item(row, [])] if self._is_open else []
        else:
            is_rest = self._is_open and row is not None
            self._is_open = is_rest and self._follows(line, (LINE,))
            if self._is_open:
                self.items[-1].more.append(line)
        self._above = line
        self._distances = ROW_DISTANCES

    def _follows(self, line: Text, distances: Sequence[float]) -> bool:
        """Tells whether a line has the right distance. Without a header above it, the first line has none."""
        above = self._above
        return above is not None and self._frame.follows(above, line, *distances)


def read_items(
    document: Document,
    items: Sequence[Item],
    currency: Currency,
    note_number: int | None,
) -> list[ItemAmounts]:
    """Reads the items, and returns the amounts of those that are clear.

    A mark at a tax rate is read only if it has the number of the sentence about the tax.
    """
    found = []
    for item in items:
        amounts = _understand(item.row, currency)
        if amounts:
            row = document.data.add_row("items")
            _read_description(row, item.description)
            _read_numbers(row, item.row, amounts)
            _read_mark(row, item.row.mark, note_number)
            found.append(amounts)
    return found


def _understand(row: Row, currency: Currency) -> ItemAmounts | None:
    """Understands the numbers of an item, if all of them are certain."""
    numbers = row.numbers
    rate = numbers.get("tax_rate")
    if rate and parse_percentage(rate.text) is None:
        return None
    quantity = parse_number(numbers["quantity"].text)
    amount = currency.parse_amount(numbers["amount"].text)
    if quantity is None or amount is None:
        return None
    amounts = ItemAmounts(None, quantity, amount)
    price = numbers.get("unit_price")
    if price is None:
        # Only a credit has no unit price.
        return amounts if amount <= 0 and _is_clear(amounts, currency) else None
    amounts = amounts._replace(unit_cost=currency.parse_price(price.text))
    has_price = amounts.unit_cost is not None
    return amounts if has_price and _is_clear(amounts, currency) else None


def _is_clear(amounts: ItemAmounts, currency: Currency) -> bool:
    """Tells whether no number has a doubtful point, or the numbers agree with each other."""
    decimals = {count_decimals(amounts.quantity or ZERO)}
    if currency.decimals != DOUBTFUL_DECIMALS:
        decimals.add(count_decimals(amounts.unit_cost or ZERO))
    return DOUBTFUL_DECIMALS not in decimals or amounts.is_product(currency.decimals)


def _read_description(row: Fields, lines: Sequence[Text]) -> None:
    """Reads the description; its last line can be a period, but not its only one."""
    others = lines[1:]
    period = parse_period(others[-1].text) if others else None
    if period is None:
        row.read("description", *lines)
        return
    row.read("description", *lines[:-1])
    row.read("period", others[-1])
    row.derive("period_start", period.start)
    row.derive("period_end", period.end)


def _read_numbers(row: Fields, line: Row, amounts: ItemAmounts) -> None:
    numbers = line.numbers
    price = numbers.get("unit_price")
    row.read("quantity", numbers["quantity"], convert=parse_number)
    row.read("unit_price", price, convert=lambda _: amounts.unit_cost)
    row.read("tax_rate", numbers.get("tax_rate"), convert=parse_percentage)
    row.read("amount", numbers["amount"], convert=lambda _: amounts.amount)


def _read_mark(row: Fields, mark: Text | None, note_number: int | None) -> None:
    if mark and parse_mark(mark.text) == note_number:
        row.read("tax_note_number", mark, convert=parse_mark)
