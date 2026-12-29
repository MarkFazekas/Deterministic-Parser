"""Understands the numbers of the layout, such as `-€1 322,35 EUR`. All amounts are in the currency of the first one."""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import CODES, can_stand_for, list_possible_decimals
from deterministic_parser.schemas.money import SIGN

NUMBER = "(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*)(?:,[0-9]+)?"
# Only the total of the purchase is printed without a space between the thousands, and only without a minus sign.
PLAIN_NUMBER = "[1-9][0-9]{3,}(?:,[0-9]+)?"
SYMBOL = f"[A-Z]{{0,3}}{SIGN}"
AMOUNT = rf"-?(?:{SYMBOL})?{NUMBER} [A-Z]{{3}}"
FIRST_AMOUNT = re.compile(rf"-?(?P<symbol>{SYMBOL})?(?P<number>{NUMBER}) (?P<code>[A-Z]{{3}})")
QUANTITY = re.compile("(?:[0-9]+|[1-9][0-9]{0,2}(?: [0-9]{3})+)(?:,[0-9]+)?")
MINUS = "-"


class Currency(NamedTuple):
    """The currency of the page, and how its amounts are printed."""

    code: str
    # A currency without a sign has none.
    symbol: str
    decimals: int

    def parse(self, text: str, number: str = NUMBER) -> Decimal | None:
        """Understands an amount with any sign. Zero has none."""
        symbol = re.escape(self.symbol)
        printed = f"-?{symbol}({number}) {self.code}"
        match = re.fullmatch(printed, text)
        if match is None:
            return None
        amount = _to_decimal(match[1])
        if _count_decimals(match[1]) != self.decimals:
            return None
        if text.startswith(MINUS):
            return -amount if amount else None
        return amount

    def parse_paid(self, text: str) -> Decimal | None:
        """Understands an amount that left the account, or zero."""
        amount = self.parse(text)
        return None if amount is None or amount > 0 else amount

    def parse_positive(self, text: str) -> Decimal | None:
        """Understands an amount that is never printed with a minus sign."""
        return None if text.startswith(MINUS) else self.parse(text)

    def parse_purchase(self, text: str) -> Decimal | None:
        """Understands the total of the purchase, which can stand without a sign and without gaps."""
        amount = self.parse(text)
        if amount is None and not text.startswith(MINUS):
            return self.parse(text, PLAIN_NUMBER)
        return amount


def find_currency(text: str) -> Currency | None:
    """Finds out from the first amount how the page prints its currency."""
    match = FIRST_AMOUNT.fullmatch(text)
    if match is None or match["code"] not in CODES:
        return None
    decimals = _count_decimals(match["number"])
    currency = Currency(match["code"], match["symbol"] or "", decimals)
    if currency.symbol and not can_stand_for(currency.symbol, currency.code):
        return None
    possible = list_possible_decimals(currency.code)
    return currency if currency.decimals in possible else None


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity such as `2,5` or `1 000`."""
    return _to_decimal(text) if QUANTITY.fullmatch(text) else None


def _count_decimals(number: str) -> int:
    _, _, decimals = number.partition(",")
    return len(decimals)


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(" ", "").replace(",", "."))
