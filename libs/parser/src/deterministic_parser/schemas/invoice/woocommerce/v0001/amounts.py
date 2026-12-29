"""Understands the amounts of the layout, such as `12500 Ft` and `12.50 €`."""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import SHARED_SIGNS, find_currency, list_possible_decimals
from deterministic_parser.schemas.sums import count_decimals

# Thousands are never separated, so "12 500 Ft", "12,500 Ft" and "12.500 Ft" are no amounts.
NUMBER = "(?:0|[1-9][0-9]*)(?:[.][0-9]+)?"
AMOUNT = re.compile(rf"(?P<number>{NUMBER}) (?P<symbol>\S+)")
# "1.000" is 1 or 1000, so three decimals have two meanings.
QUANTITY = re.compile(rf"(?!.*[.][0-9]{{3}}$){NUMBER}")


class Currency(NamedTuple):
    """What stands behind each amount of an invoice, and how many decimals each of them has."""

    symbol: str
    decimals: int

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount in this currency."""
        match = AMOUNT.fullmatch(text)
        if match is None or match["symbol"] != self.symbol:
            return None
        amount = Decimal(match["number"])
        return amount if count_decimals(amount) == self.decimals else None


def find_currency_of(total: str) -> Currency | None:
    """Finds the currency by the printed total, whose decimals must be possible for it."""
    match = AMOUNT.fullmatch(total)
    if match is None:
        return None
    symbol = match["symbol"]
    code = find_currency(symbol)
    codes = [code] if code else SHARED_SIGNS.get(symbol, ())
    decimals = count_decimals(Decimal(match["number"]))
    is_possible = any(decimals in list_possible_decimals(each) for each in codes)
    return Currency(symbol, decimals) if is_possible else None


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity such as `2.5`, but not `1.000`, which has two meanings."""
    return Decimal(text) if QUANTITY.fullmatch(text) else None
