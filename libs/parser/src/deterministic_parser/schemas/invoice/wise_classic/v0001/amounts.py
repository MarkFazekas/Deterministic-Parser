"""Understands the amounts of the layout, which have their sign and their currency before the number."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import THREE_DECIMALS, find_currency
from deterministic_parser.schemas.money import SIGN, SYMBOL, Money, parse_number
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from decimal import Decimal

# A space follows a code or an abbreviation, but not a sign such as "$". Any other gap may be a lost character.
GAP = rf"(?:(?<={SIGN})|(?<!{SIGN})\s)"
AMOUNT = re.compile(rf"(?P<sign>-?)(?P<symbol>{SYMBOL}){GAP}(?P<number>[0-9].*)")
# The numbers of decimals that an amount can have, unless its currency is divided into 1000 parts.
USUAL_DECIMALS = frozenset((0, 2))
LONG_DECIMALS = frozenset((3,))


class Style(NamedTuple):
    """How a document prints its amounts: all have the currency and the number of decimals of the total."""

    symbol: str
    decimals: int

    def parse_amount(self, text: str) -> Decimal | None:
        """Understands an amount."""
        price = self.parse_price(text)
        is_rounded = price is not None and count_decimals(price) == self.decimals
        return price if is_rounded else None

    def parse_price(self, text: str) -> Decimal | None:
        """Understands a unit cost, which may have more decimals than an amount."""
        money = parse_signed_money(text)
        if money is None or money.symbol != self.symbol:
            return None
        return money.amount if count_decimals(money.amount) >= self.decimals else None


def parse_signed_money(text: str) -> Money | None:
    """Understands an amount such as `$1,249.99` or `-KWD 0.250`."""
    match = AMOUNT.fullmatch(text)
    if match is None:
        return None
    number = parse_number(match["sign"] + match["number"])
    return None if number is None else Money(number, match["symbol"])


def find_style(total: Money) -> Style | None:
    """Finds how the amounts are printed, or nothing if the total has decimals that its currency cannot have."""
    decimals = count_decimals(total.amount)
    has_three = find_currency(total.symbol) in THREE_DECIMALS
    possible = LONG_DECIMALS if has_three else USUAL_DECIMALS
    return Style(total.symbol, decimals) if decimals in possible else None
