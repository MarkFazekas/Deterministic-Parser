"""Understands the numbers of the layout, such as `4 871,6667`, `1,5 days` and `153 498 Ft`.

The thousands are always apart, so a number without these gaps, or with one at another place, is none.
"""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence

WHOLE = r"-?(?:0|[1-9][0-9]{0,2}(?:\s[0-9]{3})*)"
NUMBER = re.compile(f"{WHOLE}(?:,[0-9]{{1,6}})?")
TOTAL = re.compile(rf"(?P<number>{NUMBER.pattern}) (?P<symbol>[^\W\d_]+|[^\w\s.,-])")
RATE = re.compile(r"(?P<number>[1-9]?[0-9](?:,[0-9]{1,2})?)\s?%")
CURRENCY = re.compile(r"[A-Z]{3}|\W")
# If the currency is not certain.
USUAL_DECIMALS = (0, 2)


class Money(NamedTuple):
    """The amount to pay with its currency as it is printed, which tells the decimals of all other amounts."""

    amount: Decimal
    symbol: str

    @property
    def decimals(self) -> int:
        """The number of decimals that every amount of the document has, but not the unit prices."""
        return count_decimals(self.amount)

    def parse(self, text: str) -> Decimal | None:
        """Understands another amount of the document."""
        number = parse_number(text)
        if number is None or count_decimals(number) != self.decimals:
            return None
        return number


def parse_number(text: str) -> Decimal | None:
    """Understands a number, which a line break can divide where it has a gap."""
    if NUMBER.fullmatch(text) is None:
        return None
    return Decimal("".join(text.split()).replace(",", "."))


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate in percent."""
    match = RATE.fullmatch(text)
    return parse_number(match["number"]) if match else None


def parse_total(text: str) -> Money | None:
    """Understands the amount to pay, if its currency can have its number of decimals."""
    match = TOTAL.fullmatch(text)
    amount = parse_number(match["number"]) if match else None
    if match is None or amount is None:
        return None
    money = Money(amount, match["symbol"])
    return money if money.decimals in _list_decimals(money.symbol) else None


def _list_decimals(symbol: str) -> Sequence[int]:
    currency = find_currency(symbol)
    if currency:
        return list_possible_decimals(currency)
    # A word such as "Paid" is no currency.
    return () if CURRENCY.fullmatch(symbol) is None else USUAL_DECIMALS
