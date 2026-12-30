"""Understands the rows of the table and reads them."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.closing import ItemNumbers
from deterministic_parser.schemas.invoice.billingo.codes import fits
from deterministic_parser.schemas.invoice.billingo.v0002.amounts import parse_code, parse_rate
from deterministic_parser.schemas.invoice.billingo.v0002.labels import STATUS
from deterministic_parser.schemas.invoice.billingo.v0002.rows import GROSS, NAME, NET, QUANTITY, RATE, UNIT_PRICE

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billingo.v0002.amounts import Money
    from deterministic_parser.schemas.invoice.billingo.v0002.rows import Row

# With a decimal point, although the amounts have a comma.
QUANTITY_NUMBER = r"-?(?:0|[1-9][0-9]*)(?:[.][0-9]{1,8})?"
FIRST_NUMBER = rf"^{QUANTITY_NUMBER}(?=\s|$)"
# A single word such as "pcs" or "days/month", with or without the digit of a square meter. A second one behind it is no
# part of it.
UNIT = r"[^\W\d_]+(?:[./-]+[^\W\d_]+)*[.23²³]?"
# The point in front of them could be one of thousands.
THREE_DECIMALS = "[.][0-9]{3}$"


class NotUnderstoodError(ValueError):
    """A number of a row is not certain, so the row is not read."""


class Quantity(NamedTuple):
    """The number in the column of the quantity, and the unit behind it if there is one."""

    number: Text | None
    unit: Text

    def parse(self) -> Decimal | None:
        """Understands the number, if nothing or a unit is behind it."""
        is_right = not self.unit or fits(UNIT, self.unit.text)
        return Decimal(self.number.text) if self.number and is_right else None


class Item(NamedTuple):
    """A row whose numbers are understood."""

    row: Row
    quantity: Quantity
    numbers: ItemNumbers


def understand(row: Row, money: Money) -> Item | None:
    """Understands the numbers of a row, or nothing if one of them is not certain."""
    quantity = _split_quantity(row.cells[QUANTITY][0])
    printed = row.get_text(RATE)
    rate = parse_rate(printed)
    try:
        numbers = ItemNumbers(
            quantity=_expect(quantity.parse()),
            unit_price=_expect(money.parse_price(row.get_text(UNIT_PRICE))),
            net=_expect(money.parse_row(row.get_text(NET))),
            rate=rate,
            code=_expect(parse_code(printed)) if rate is None else None,
            gross=_expect(money.parse_row(row.get_text(GROSS))),
        )
    except NotUnderstoodError:
        return None
    return Item(row, quantity, numbers)


def read_item(document: Document, item: Item, money: Money) -> None:
    """Reads a row into the data."""
    row = item.row
    fields = document.data.add_row("items")
    fields.read(NAME, *row.cells[NAME])
    fields.read("note", *row.note)
    fields.read(QUANTITY, item.quantity.number, convert=Decimal)
    fields.read("unit", item.quantity.unit)
    # The unit price is understood already, and it can have more decimals than the others.
    for name in (UNIT_PRICE, NET, GROSS):
        fields.read(name, *row.cells[name], convert=money.parse_price)
    # Only one of them is understood.
    fields.read(RATE, *row.cells[RATE], convert=parse_rate)
    fields.read("vat_code", *row.cells[RATE], convert=parse_code)


def check_item(document: Document, item: Item) -> None:
    """Warns about words such as "void", and if a quantity could be a thousand times as much and no price proves it."""
    STATUS.warn_about_items(document, item.row.cells[NAME])
    STATUS.warn_about_sentences(document, [*item.row.note, item.quantity.unit])
    number = item.quantity.number
    if number and not item.numbers.unit_price and number.search(THREE_DECIMALS):
        message = f'"{number.text}" is read with a decimal point. The row has no price, so no sum proves it.'
        document.warn("ambiguous_number", message, number)


def _split_quantity(cell: Text) -> Quantity:
    number = cell.search(FIRST_NUMBER)
    return Quantity(number, cell.leave_out(number) if number else cell)


def _expect[Understood](found: Understood | None) -> Understood:
    if found is None:
        raise NotUnderstoodError
    return found
