"""Understands the amounts of the layout, such as `$86.40`, `(-)€7,60`, `¥8400` and `KWD 19.750`."""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import (
    CODES,
    SHARED_SIGNS,
    SYMBOLS,
    THREE_DECIMALS,
    count_usual_decimals,
    find_currency,
)

KNOWN_SIGNS = (*SYMBOLS, *SHARED_SIGNS)
SIGNS = "|".join(map(re.escape, KNOWN_SIGNS))
# Thousands are never separated.
WHOLE = "0|[1-9][0-9]*"
SYMBOL = rf"(?:(?P<code>[A-Z]{{3}}) |(?P<sign>{SIGNS}))"
NUMBER = f"(?P<whole>{WHOLE})(?:(?P<point>[.,])(?P<rest>[0-9]+))?"
AMOUNT = rf"(?P<minus>\(-\))?{SYMBOL}{NUMBER}"
MONEY = re.compile(AMOUNT)
# At the end of a line whose name nearly touches the amount.
LAST_AMOUNT = rf"(?<=\s){AMOUNT}$"
QUANTITY = re.compile(rf"(?:{WHOLE})(?:[.](?P<rest>[0-9]+))?")
# With a point before three digits, nobody knows whether they are thousands.
DOUBTFUL_DECIMALS = 3


class Money(NamedTuple):
    """An amount with its currency as it is printed."""

    amount: Decimal
    symbol: str
    # Whether "(-)" is before it. Then the amount is negative.
    is_reduction: bool


def parse_money(text: str) -> Money | None:
    """Understands an amount, which has no decimals or all of its currency."""
    match = MONEY.fullmatch(text)
    if match is None:
        return None
    code, sign, point, rest = match.group("code", "sign", "point", "rest")
    if code and code not in CODES:
        return None
    symbol = code or sign
    if rest and not _is_clear(symbol, point, len(rest)):
        return None
    amount = Decimal(f"{match['whole']}.{rest or ''}")
    is_reduction = match["minus"] is not None
    return Money(-amount if is_reduction else amount, symbol, is_reduction)


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity such as `2` or `1.5`."""
    match = QUANTITY.fullmatch(text)
    if match is None:
        return None
    rest = match["rest"] or ""
    return None if len(rest) == DOUBTFUL_DECIMALS else Decimal(text)


def _is_clear(symbol: str, point: str, count: int) -> bool:
    """Tells whether the digits behind a point or a comma are the decimals, and not thousands."""
    currency = find_currency(symbol)
    if count != count_usual_decimals(currency):
        return False
    return point == "." or currency not in THREE_DECIMALS
