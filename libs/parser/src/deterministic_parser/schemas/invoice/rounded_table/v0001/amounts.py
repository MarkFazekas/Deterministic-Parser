"""Understands the amounts of the layout, such as `€6.300.12` and `¥6.300`.

The same point separates thousands and decimals. So only the number of decimals of the currency says what an amount
means: `€6.300.12` is 6300.12, `KWD 1.849.375` is 1849.375, `¥6.300` is 6300, and `€6.300` is nothing.
"""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import (
    CODES,
    SHARED_SIGNS,
    WHOLE_CURRENCIES,
    find_currency,
    list_possible_decimals,
)
from deterministic_parser.schemas.sums import ZERO, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

PRINTED = re.compile(r"(?P<symbol>[^\s\d.-]+)(?P<gap> ?)(?P<number>-?[0-9.]+)")
WHOLE = "[1-9][0-9]{0,2}(?:[.][0-9]{3})*"
PERCENTAGE = re.compile(r"(?P<number>0|[1-9][0-9]*|[0-9]+[.][0-9]*[1-9])%")
# Never with thousands or with zeros at the end.
QUANTITY = re.compile(r"0|[1-9][0-9]*|(?:0|[1-9][0-9]*)[.][0-9]*[1-9]")
GROUP_DIGITS = 3


class Printed(NamedTuple):
    """The parts of an amount, whose number is not understood yet."""

    symbol: str
    number: str

    def parse(self, decimals: int) -> Decimal | None:
        """Understands the number if it has these decimals. Zero is printed without any."""
        if self.number == "0":
            return ZERO
        pattern = f"-?{WHOLE}"
        if decimals:
            pattern = rf"-?(?:0|{WHOLE})[.][0-9]{{{decimals}}}"
        if re.fullmatch(pattern, self.number) is None:
            return None
        digits = self.number.replace(".", "")
        return Decimal(digits).scaleb(-decimals)


class Notation(NamedTuple):
    """How the document prints its amounts."""

    symbol: str
    decimals: int

    @property
    def is_doubtful(self) -> bool:
        """Tells whether amounts in this currency can also have decimals, although these have none."""
        return self.decimals == 0 and find_currency(self.symbol) not in WHOLE_CURRENCIES

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount."""
        printed = split_amount(text)
        if printed is None or printed.symbol != self.symbol:
            return None
        return printed.parse(self.decimals)


def split_amount(text: str) -> Printed | None:
    """Splits an amount, which may be broken behind its minus or in the place of its space."""
    joined = text.replace("-\n", "-").replace("\n", " ")
    match = PRINTED.fullmatch(joined)
    if match is None:
        return None
    symbol, gap, number = match.groups()
    # Only a code has a space behind it. A sign has one before a certain zero, the VAT of a free shipping.
    needs_gap = symbol in CODES
    is_clear = number == "0" or needs_gap == bool(gap)
    return Printed(symbol, number) if is_clear else None


def find_notation(total: str, others: Iterable[str]) -> Notation | None:
    """Finds the only number of decimals with which the total and, if possible, all other amounts can be understood."""
    printed = split_amount(total)
    if printed is None:
        return None
    amounts = [amount for amount in map(split_amount, others) if amount]
    possible = _find_decimals([printed], _list_decimals(printed.symbol))
    fitting = _find_decimals(amounts, possible) or possible
    # Zero is the same with any decimals.
    numbers = {amount.number for amount in (printed, *amounts)}
    is_doubtful = len(fitting) > 1 and numbers != {"0"}
    if is_doubtful or not fitting:
        return None
    return Notation(printed.symbol, fitting[-1])


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `8.25%`."""
    match = PERCENTAGE.fullmatch(text)
    return Decimal(match["number"]) if match else None


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity such as `32.5`. A long one is broken anywhere."""
    digits = text.replace("\n", "")
    return Decimal(digits) if QUANTITY.fullmatch(digits) else None


def can_be_thousands(quantity: Decimal) -> bool:
    """Tells whether a point in a quantity, as in `1.125`, can also be a sign between thousands."""
    return count_decimals(quantity) == GROUP_DIGITS


def _list_decimals(symbol: str) -> Sequence[int]:
    code = find_currency(symbol)
    shared = SHARED_SIGNS.get(symbol, frozenset())
    codes = {code} if code else shared
    counts = map(list_possible_decimals, codes)
    return sorted(set().union(*counts))


def _find_decimals(amounts: Iterable[Printed], possible: Iterable[int]) -> Sequence[int]:
    """Finds the numbers of decimals with which all amounts can be understood."""
    return [decimals for decimals in possible if _are_clear(amounts, decimals)]


def _are_clear(amounts: Iterable[Printed], decimals: int) -> bool:
    return all(amount.parse(decimals) is not None for amount in amounts)
