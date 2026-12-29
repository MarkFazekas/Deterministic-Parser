"""Understands the rows of the table and reads them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import parse_number, parse_rate
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import (
    AMOUNTS,
    COLUMNS,
    NAME,
    QUANTITY,
    RATE,
    UNIT_PRICE,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import fits
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.sum_check import ItemNumbers

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import Row
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines

# At the start of a quantity. A long one is divided at its gaps, and then the unit can stand below it.
FIRST_NUMBER = r"^-?[0-9][0-9 ]*(?:,[0-9]+)?(?=\s|$)"
# A single word, so that a second one behind it is not taken for a part of it.
UNIT = r"[^\W\d_][^\s:]*"
# A code that is broken at the end of its line is longer than any usual one.
LONG_CODE = 5
NUMBER_COLUMNS = (QUANTITY, UNIT_PRICE, *AMOUNTS)


class NotUnderstoodError(ValueError):
    """A number of a row is not certain, so the row is not read."""


class Quantity(NamedTuple):
    """The number and the unit in the column of the quantity."""

    number: Lines
    unit: Lines

    def parse(self) -> Decimal | None:
        """Understands the number, if the rest has the form of a unit."""
        is_clear = not self.unit or self._has_unit()
        return parse_number(_join(self.number)) if is_clear else None

    def _has_unit(self) -> bool:
        if not self.number or len(self.unit) > 1:
            return False
        first, *others = self.number
        # Below a short number, which has space beside it, there is no unit but another text.
        if not others and self.unit[0].top > first.bottom:
            return False
        return fits(UNIT, _join(self.unit))


class Item(NamedTuple):
    """A row whose numbers are understood."""

    row: Row
    quantity: Quantity
    numbers: ItemNumbers


def understand(row: Row, money: Money) -> Item | None:
    """Understands the numbers of a row, or nothing if one of them is not certain."""
    if not all(map(row.list_parts, COLUMNS)):
        return None
    quantity = _split_quantity(row.list_parts(QUANTITY))
    try:
        numbers = _parse_numbers(row, quantity, money)
    except NotUnderstoodError:
        return None
    # A digit below a number looks like the rest of it. So then the other numbers have to prove it.
    is_long = any("\n" in row.join(name) for name in NUMBER_COLUMNS)
    is_certain = not is_long or numbers.is_certain(money.decimals)
    return Item(row, quantity, numbers) if is_certain else None


def read_item(document: Document, item: Item, money: Money) -> None:
    """Reads a row into the data."""
    row = item.row
    fields = document.data.add_row("items")
    fields.read(NAME, *row.list_parts(NAME))
    fields.read("note", *row.note)
    fields.read(QUANTITY, *item.quantity.number, convert=parse_number)
    fields.read("unit", *item.quantity.unit)
    fields.read(UNIT_PRICE, *row.list_parts(UNIT_PRICE), convert=parse_number)
    for name in AMOUNTS:
        fields.read(name, *row.list_parts(name), convert=money.parse)
    if item.numbers.code is None:
        fields.read(RATE, *row.list_parts(RATE), convert=parse_rate)
    else:
        fields.read("vat_code", *row.list_parts(RATE), convert=_parse_code)


def _parse_numbers(row: Row, quantity: Quantity, money: Money) -> ItemNumbers:
    amounts = [money.parse(row.join(name)) for name in AMOUNTS]
    net, vat, gross = map(_expect, amounts)
    printed = row.join(RATE)
    rate = parse_rate(printed)
    code = _expect(_parse_code(printed)) if rate is None else None
    return ItemNumbers(
        quantity=_expect(quantity.parse()),
        unit_price=_expect(parse_number(row.join(UNIT_PRICE))),
        net=net,
        rate=rate,
        code=code,
        vat=vat,
        gross=gross,
    )


def _split_quantity(parts: Lines) -> Quantity:
    numbers: list[Text] = []
    units: list[Text] = []
    for part in parts:
        number = None if units else part.search(FIRST_NUMBER)
        unit = part.leave_out(number) if number else part
        if number:
            numbers.append(number)
        if unit:
            units.append(unit)
    return Quantity(numbers, units)


def _parse_code(text: str) -> str | None:
    """Understands a code such as `TRL`, which can be broken if it is long."""
    first, *others = text.split("\n")
    code = "".join((first, *others))
    is_broken_rightly = not others or len(first) >= LONG_CODE
    return code if code.isalpha() and code.isupper() and is_broken_rightly else None


def _join(parts: Lines) -> str:
    return "\n".join(part.text for part in parts)


def _expect[Understood](found: Understood | None) -> Understood:
    if found is None:
        raise NotUnderstoodError
    return found
