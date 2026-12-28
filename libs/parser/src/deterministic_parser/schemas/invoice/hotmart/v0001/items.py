"""Reads the items, which may continue on the next pages."""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.amounts import join_number, parse_number
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import has_label
from deterministic_parser.schemas.invoice.hotmart.v0001.table import ITEM_TO_ITEM, TABLE_LINE
from deterministic_parser.schemas.sums import ItemAmounts

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.amounts import Style
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance
    from deterministic_parser.schemas.invoice.hotmart.v0001.table import Row, Table

HEADER_TO_ITEM: Distance = (17.1, 18.9)
# The space for the numbers in their columns.
NUMBER_WIDTHS = (61.9, 92.4, 92.4)
NUMBER_NAMES = ("quantity", "unit_price", "total")


class Item(NamedTuple):
    """The lines of an item, the first of which has the number and the amounts."""

    rows: list[Row]

    def list_lines(self, column: int) -> list[Text]:
        """Lists the lines of the quantity, the unit price or the total."""
        parts = [row.numbers[column] for row in self.rows]
        return list(filter(None, parts))

    def has_numbers_above(self, row: Row) -> bool:
        """Tells whether each number of a line can continue one that has a part in the line above it."""
        last = self.rows[-1]
        pairs = zip(last.numbers, row.numbers, strict=True)
        return all(above or not below for above, below in pairs)

    @property
    def is_broken(self) -> bool:
        """Tells whether a number takes several lines."""
        below = [row.numbers for row in self.rows[1:]]
        return any(map(any, below))


def find_items(table: Table, lines: Sequence[Text], headers: Sequence[Text]) -> list[Item]:
    """Puts the lines of each item together. It ends at the first line that is not certain."""
    items: list[Item] = []
    above = table.header
    distance = HEADER_TO_ITEM
    for line in lines:
        if line in headers:
            distance = HEADER_TO_ITEM
        elif _add_line(table, items, line, above, distance):
            distance = ITEM_TO_ITEM
        else:
            break
        above = line
    return items


def read_items(document: Document, table: Table, items: Sequence[Item], style: Style) -> list[ItemAmounts]:
    """Reads the items, and returns the amounts of those that are clear."""
    amounts = []
    for number, item in enumerate(items, start=1):
        found = _understand(table, item, style)
        printed = item.rows[0].number.text
        # The items are counted, so a number that is missing or twice shows that a line is not what it seems.
        if found and printed == str(number):
            _read_item(document, item, found)
            amounts.append(found)
    return amounts


def _add_line(table: Table, items: list[Item], line: Text, above: Text, distance: Distance) -> bool:
    """Adds a line that starts an item at this distance, or one that continues the last item."""
    row = table.split(line)
    if row is None or has_label(row.description or line):
        return False
    if row.number:
        is_next = table.frame.is_below(above, line, distance)
        is_first = is_next and all(row.numbers)
        items.extend([Item([row])] if is_first else [])
        return is_first
    # An item goes on at the next page only below a repeated header, whose place is on the same page.
    if not items or not table.frame.is_below(above, line, TABLE_LINE):
        return False
    last = items[-1].rows[-1].line
    is_joined = last.page == line.page or table.frame.is_full(last)
    is_next = is_joined and items[-1].has_numbers_above(row)
    items[-1].rows.extend([row] if is_next else [])
    return is_next


def _read_item(document: Document, item: Item, amounts: ItemAmounts) -> None:
    row = document.data.add_row("items")
    row.read("number", item.rows[0].number, convert=int)
    row.read("description", *(each.description for each in item.rows))
    numbers = (amounts.quantity, amounts.unit_cost, amounts.amount)
    for column, name in enumerate(NUMBER_NAMES):
        convert = partial(_replace, number=numbers[column])
        row.read(name, *item.list_lines(column), convert=convert)


def _understand(table: Table, item: Item, style: Style) -> ItemAmounts | None:
    """Understands the numbers of an item, if all of them are certain."""
    columns = map(item.list_lines, range(len(NUMBER_WIDTHS)))
    pairs = zip(columns, NUMBER_WIDTHS, strict=True)
    texts = [join_number(table.frame, lines, width) for lines, width in pairs]
    quantity = parse_number(texts[0])
    unit_price = style.parse_price(texts[1])
    total = style.parse_rounded(texts[2])
    if quantity is None or unit_price is None or total is None:
        return None
    amounts = ItemAmounts(unit_price, quantity, total)
    if item.is_broken or style.is_doubtful(unit_price, quantity):
        # Then the numbers are clear only if they agree with each other.
        return amounts if amounts.is_product(style.decimals) else None
    return amounts


def _replace(_: str, number: Decimal | None) -> Decimal | None:
    return number
