"""Understands the numbers of the layout, which have dots between the thousands and a comma before the decimals."""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import CODES, SYMBOLS, THREE_DECIMALS, find_currency
from deterministic_parser.schemas.money import SIGN

NUMBER = "-?(?:0|[1-9][0-9]{0,2}(?:[.][0-9]{3})*)(?:,[0-9]+)?"
MONEY = re.compile(rf"(?P<number>{NUMBER})\s?(?P<symbol>[^\s0-9.,-]+)")
RATE = re.compile(r"(?P<number>(?:0|[1-9][0-9]{0,2}),[0-9]{2,})\s?%")
# Those that have no smaller unit.
WHOLE_CURRENCIES = frozenset(
    (
        *("BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW"),
        *("PYG", "RWF", "UGX", "VND", "VUV", "XAF", "XOF", "XPF"),
    )
)
USUAL_DECIMALS = 2


class Money(NamedTuple):
    """An amount with the number of its decimals, and its currency as it is printed."""

    amount: Decimal
    decimals: int
    symbol: str

    @property
    def unit(self) -> int:
        """The number of decimals of the currency."""
        currency = find_currency(self.symbol)
        if currency in WHOLE_CURRENCIES:
            return 0
        return 3 if currency in THREE_DECIMALS else USUAL_DECIMALS


def parse_number(text: str) -> Decimal | None:
    """Understands a number such as `1.250,5`. Its lines are put together."""
    joined = _join(text)
    return _to_decimal(joined) if re.fullmatch(NUMBER, joined) else None


def parse_money(text: str) -> Money | None:
    """Understands an amount such as `-1.240,50 €`, if it has as many decimals as its currency."""
    money = parse_price(text)
    has_right_decimals = money is not None and money.decimals == money.unit
    return money if has_right_decimals else None


def parse_price(text: str) -> Money | None:
    """Understands the price of a unit, which may have more decimals than its currency."""
    match = MONEY.fullmatch(_join(text))
    if match is None or not _is_symbol(match["symbol"]):
        return None
    _, _, decimals = match["number"].partition(",")
    amount = _to_decimal(match["number"])
    money = Money(amount, len(decimals), match["symbol"])
    return money if money.decimals >= money.unit else None


def parse_rate(text: str) -> Decimal | None:
    """Understands a percentage such as `8,125 %`."""
    match = RATE.fullmatch(text)
    return _to_decimal(match["number"]) if match else None


def _is_symbol(symbol: str) -> bool:
    """Tells whether a text is a currency. A sign that several currencies share is one, but `No$` is not."""
    is_shared = re.fullmatch(SIGN, symbol) is not None
    return is_shared or symbol in CODES or symbol in SYMBOLS


def _join(text: str) -> str:
    return text.replace("\n", "")


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(".", "").replace(",", "."))
