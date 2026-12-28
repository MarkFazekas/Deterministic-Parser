"""Understands the numbers of the layout, such as `USD -1,234.50`, and checks whether they add up."""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import CODES, THREE_DECIMALS

# Thousands are always separated.
NUMBER = "-?(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
MONEY = re.compile(f"(?P<currency>[A-Z]{{3}}) (?P<number>{NUMBER})")
PERCENTAGE = re.compile(rf"(?P<number>{NUMBER})\s?%")
# spell-checker:disable-next-line -- currency codes are no words
NO_DECIMALS_CODES = "BIF CLP DJF GNF ISK JPY KMF KRW PYG RWF UGX VND VUV XAF XOF XPF"
NO_DECIMALS = frozenset(NO_DECIMALS_CODES.split())
USUAL_DECIMALS = 2
HALF = Decimal("0.5")


class Money(NamedTuple):
    """An amount after its currency code."""

    currency: str
    amount: Decimal


def parse_number(text: str) -> Decimal | None:
    """Understands a number such as `1,249.5`."""
    return _to_decimal(text) if re.fullmatch(NUMBER, text) else None


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `-12.5%`."""
    match = PERCENTAGE.fullmatch(text)
    return _to_decimal(match["number"]) if match else None


def parse_price(text: str) -> Money | None:
    """Understands a unit price, which has at least the decimals of its currency."""
    match = MONEY.fullmatch(text)
    if match is None or match["currency"] not in CODES:
        return None
    money = Money(match["currency"], _to_decimal(match["number"]))
    is_clear = count_decimals(money.amount) >= count_usual_decimals(money.currency)
    return money if is_clear else None


def parse_money(text: str) -> Money | None:
    """Understands a rounded amount. It has the decimals of its currency, so `EUR 1.234` is not clear."""
    money = parse_price(text)
    if money is None:
        return None
    is_rounded_amount = count_decimals(money.amount) == count_usual_decimals(money.currency)
    return money if is_rounded_amount else None


def count_usual_decimals(currency: str) -> int:
    """Counts the decimals to which amounts in a currency are rounded."""
    if currency in NO_DECIMALS:
        return 0
    return USUAL_DECIMALS + 1 if currency in THREE_DECIMALS else USUAL_DECIMALS


def count_decimals(number: Decimal) -> int:
    """Counts the digits after the decimal point."""
    _, _, fraction = str(number).partition(".")
    return len(fraction)


def is_rounded(printed: Decimal, exact: Decimal, decimals: int) -> bool:
    """Tells whether a number can be the rounded form of another one; a half may go up or down."""
    return abs(printed - exact).scaleb(decimals) <= HALF


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(",", ""))
