"""Understands the rows of the table and reads them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import parse_number, parse_rate
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import (
    AMOUNTS,
    NAME,
    QUANTITY,
    RATE,
    UNIT_PRICE,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import STATUS
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import fits
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.sum_check import ItemNumbers
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document, Fields, Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import Cells, Row

# At the start of a quantity.
FIRST_NUMBER = r"^-?[0-9][0-9 ]*(?:,[0-9]+)?(?=\s|$)"
# A single word, so that a second one behind it is not taken for a part of it.
UNIT = r"[^\W\d_][^\s:]*"


class NotUnderstoodError(ValueError):
    """A number of a row is not certain, so the row is not read."""


class Quantity(NamedTuple):
    """The number and the unit in the column of the quantity."""

    number: Text | None
    unit: Text

    def parse(self) -> Decimal | None:
        """Understands the number, if the rest has the form of a unit."""
        is_clear = not self.unit or fits(UNIT, self.unit.text)
        return parse_number(self.number.text) if self.number and is_clear else None


class Item(NamedTuple):
    """A row whose numbers are understood."""

    row: Row
    cells: Cells
    quantity: Quantity
    numbers: ItemNumbers


def understand(row: Row, money: Money) -> Item | None:
    """Understands the numbers of a row, or nothing if one of them is not certain.

    No document has a number that goes on on the next line, so a digit below one is another text.
    """
    cells = row.numbers
    if cells is None:
        return None
    quantity = _split_quantity(cells[QUANTITY])
    try:
        numbers = _parse_numbers(cells, quantity, money)
    except NotUnderstoodError:
        return None
    return Item(row, cells, quantity, numbers)


def read_item(document: Document, item: Item, money: Money) -> None:
    """Reads a row into the data."""
    row, cells = item.row, item.cells
    fields = document.data.add_row("items")
    fields.read(NAME, *row.names)
    STATUS.warn_about_items(document, row.names)
    fields.read("note", *row.note)
    _read_quantity(document, fields, item)
    fields.read(UNIT_PRICE, cells[UNIT_PRICE], convert=parse_number)
    for name in AMOUNTS:
        fields.read(name, cells[name], convert=money.parse)
    if item.numbers.code is None:
        fields.read(RATE, cells[RATE], convert=parse_rate)
    else:
        fields.read("vat_code", cells[RATE], convert=_parse_code)


def _read_quantity(document: Document, fields: Fields, item: Item) -> None:
    number, unit = item.quantity
    fields.read(QUANTITY, number, convert=parse_number)
    fields.read("unit", unit)
    STATUS.warn_about_sentences(document, [*item.row.note, unit])
    if number and not item.numbers.unit_price:
        warn_about_quantity(document, number)


def _parse_numbers(cells: Cells, quantity: Quantity, money: Money) -> ItemNumbers:
    amounts = [money.parse(cells[name].text) for name in AMOUNTS]
    net, vat, gross = map(_expect, amounts)
    printed = cells[RATE].text
    rate = parse_rate(printed)
    code = _expect(_parse_code(printed)) if rate is None else None
    return ItemNumbers(
        quantity=_expect(quantity.parse()),
        unit_price=_expect(parse_number(cells[UNIT_PRICE].text)),
        net=net,
        rate=rate,
        code=code,
        vat=vat,
        gross=gross,
    )


def _split_quantity(cell: Text) -> Quantity:
    number = cell.search(FIRST_NUMBER)
    return Quantity(number, cell.leave_out(number) if number else cell)


def _parse_code(text: str) -> str | None:
    """Understands a code such as `TRL`."""
    return text if text.isalpha() and text.isupper() else None


def _expect[Understood](found: Understood | None) -> Understood:
    if found is None:
        raise NotUnderstoodError
    return found
