"""Understands the amounts of the table and the summary before anything is read, because they prove what is what."""

import re
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import count_usual_decimals, find_currency, list_possible_decimals
from deterministic_parser.schemas.invoice.netfone.v0001.values import (
    DURATION,
    NUMBER,
    UNIT,
    parse_amount,
    parse_exact,
    parse_rate,
)
from deterministic_parser.schemas.sums import HALF, ZERO, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.netfone.v0001.rows import Row
    from deterministic_parser.schemas.invoice.netfone.v0001.summary import Rate, Summary

MINUTE = 60
QUANTITY = f"(?:{DURATION}|{NUMBER})(?: {UNIT})?"


class Sums(NamedTuple):
    """The three amounts of an item, of some of them or of all."""

    net: Decimal
    vat: Decimal
    gross: Decimal


NOTHING = Sums(ZERO, ZERO, ZERO)


class Quantity(NamedTuple):
    """The printed quantity or duration, and the unit behind it."""

    number: Text
    unit: Text | None
    is_duration: bool

    @property
    def amount(self) -> Decimal:
        """The quantity, or the minutes of the duration."""
        printed = self.number.text
        if not self.is_duration:
            return parse_exact(printed) or ZERO
        minutes, seconds = printed.split(":")
        return int(minutes) + Decimal(int(seconds)) / MINUTE


class ItemNumbers(NamedTuple):
    """The numbers of an item."""

    rate: Decimal
    quantity: Quantity
    unit_price: Decimal
    sums: Sums

    @property
    def product(self) -> Decimal:
        """The unit price times the printed quantity."""
        return self.quantity.amount * self.unit_price


class RateSums(NamedTuple):
    """The numbers of a line in the tax summary."""

    rate: Decimal
    net: Decimal
    vat: Decimal

    @property
    def sums(self) -> Sums:
        """The two amounts, and both together."""
        return Sums(self.net, self.vat, self.net + self.vat)


class Totals(NamedTuple):
    """The numbers of the summary."""

    # It is nothing if there is no rounding.
    rounding: Decimal | None
    sums: Sums
    net: Decimal
    gross: Decimal
    payable: Decimal
    rates: Sequence[RateSums]
    # To which the totals are rounded.
    decimals: int


def add(rows: Iterable[Sums]) -> Sums:
    """Adds up each of the three amounts."""
    columns = zip(NOTHING, *rows, strict=True)
    return Sums(*(sum(column, ZERO) for column in columns))


def understand_sums(cells: Sequence[Text]) -> Sums | None:
    """Understands three amounts."""
    amounts = _understand_all(cells)
    return Sums(*amounts) if amounts else None


def _understand_all(cells: Sequence[Text]) -> Sequence[Decimal]:
    """Understands several amounts, or none if one of them has another form."""
    amounts = [parse_amount(cell.text) for cell in cells]
    known = [amount for amount in amounts if amount is not None]
    return known if len(known) == len(cells) else ()


def understand_quantity(cell: Text) -> Quantity | None:
    """Splits "17:45 min", "3 pcs" and "1"."""
    if not re.fullmatch(QUANTITY, cell.text):
        return None
    unit = cell.search(f"{UNIT}$")
    number = cell.leave_out(unit) if unit else cell
    is_duration = ":" in number.text
    is_number = is_duration or parse_exact(number.text) is not None
    return Quantity(number, unit, is_duration) if is_number else None


def understand_item(row: Row) -> ItemNumbers | None:
    """Understands all numbers of an item."""
    rate_cell, quantity_cell, price_cell, *amounts = row.cells
    quantity, sums = understand_quantity(quantity_cell), understand_sums(amounts)
    if quantity is None or sums is None:
        return None
    rate, unit_price = parse_rate(rate_cell.text), parse_exact(price_cell.text)
    if rate is None or unit_price is None:
        return None
    return ItemNumbers(rate, quantity, unit_price, sums)


def understand_rounding(row: Row) -> Decimal | None:
    """Understands the rounding: one piece without VAT whose price is less than one, the same in all columns."""
    numbers = understand_item(row)
    if numbers is None or numbers.rate or numbers.quantity.number.text != "1":
        return None
    price = numbers.unit_price
    is_repeated = numbers.sums == (price, ZERO, price)
    return price if is_repeated and abs(price) <= HALF else None


def understand_summary(summary: Summary, symbol: str) -> Totals | None:
    """Understands all numbers of the summary, whose tax bases have the same currency as the table."""
    rounding = understand_rounding(summary.rounding) if summary.rounding else None
    if summary.rounding and rounding is None:
        return None
    cells = [pair.amount for pair in (summary.net, summary.gross, summary.payable)]
    amounts = _understand_all((*summary.total.cells, *cells))
    understand_rate = partial(_understand_rate, symbol=symbol)
    rates = list(filter(None, map(understand_rate, summary.rates)))
    if not amounts or len(rates) < len(summary.rates):
        return None
    *sums, net, gross, payable = amounts
    decimals = _count_decimals(symbol, amounts)
    return Totals(rounding, Sums(*sums), net, gross, payable, rates, decimals)


def _understand_rate(printed: Rate, symbol: str) -> RateSums | None:
    rate = parse_rate(printed.rate.text.removesuffix("%"))
    base = parse_base(printed.base.text, symbol)
    vat = parse_amount(printed.vat.text)
    if rate is None or base is None or vat is None:
        return None
    return RateSums(rate, base, vat)


def parse_base(text: str, symbol: str) -> Decimal | None:
    """Understands an amount with the symbol of the currency right behind it, such as "5 780Ft"."""
    return parse_amount(text.removesuffix(symbol)) if text.endswith(symbol) else None


def _count_decimals(symbol: str, totals: Iterable[Decimal]) -> int:
    """Tells to how many decimals the totals are rounded. They are printed without zeros at the end."""
    currency = find_currency(symbol)
    possible = list_possible_decimals(currency) if currency else (0, count_usual_decimals(None))
    has_decimals = any(map(count_decimals, totals))
    return max(possible) if has_decimals else min(possible)
