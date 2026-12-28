"""Understands printed numbers and amounts. What it does not understand for certain is nothing."""

import re
from decimal import Decimal
from typing import NamedTuple

NUMBER = "-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:[.][0-9]+)?"
LETTERS = r"[^\W\d_]+"
# The signs of the currencies, such as those of the dollar, the yen and the euro.
SIGN = "[$\u00a2-\u00a5\u20a0-\u20cf]"
# Letters, a sign or both. A dot belongs to them only where no digit follows, because ".50" is an amount.
SYMBOL = rf"F\s?CFA|(?:{LETTERS})?{SIGN}|{LETTERS}(?:[.](?![0-9]))?"
MONEY = re.compile(rf"(?P<before>{SYMBOL})?\s?(?P<number>{NUMBER})\s?(?P<after>{SYMBOL})?")
PERCENTAGE = re.compile(rf"(?P<number>{NUMBER})\s?%")


class Money(NamedTuple):
    """An amount with its currency as it is printed."""

    amount: Decimal
    symbol: str


def parse_number(text: str) -> Decimal | None:
    """Understands a number such as `1,249.99`."""
    return _to_decimal(text) if re.fullmatch(NUMBER, text) else None


def parse_money(text: str) -> Money | None:
    """Understands an amount with its currency before or after it, such as `US$ -40.50` or `7.792 KWD`."""
    match = MONEY.fullmatch(text)
    if match is None:
        return None
    symbols = list(filter(None, match.group("before", "after")))
    if len(symbols) != 1:
        return None
    return Money(_to_decimal(match["number"]), symbols[0])


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `8.25 %`."""
    match = PERCENTAGE.fullmatch(text)
    return _to_decimal(match["number"]) if match else None


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(",", ""))
