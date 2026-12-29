"""Understands the numbers of the layout, such as `7.5 m`, `96 479 Ft` and `27%`.

Every amount is printed as a whole number. Three digits always have a gap before them if there are more, so a number
without one, or with one at another place, is none. A quantity has a decimal point and no gaps.
"""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals

WHOLE = r"0|-?[1-9][0-9]{0,2}(?:\s[0-9]{3})*"
AMOUNT = re.compile(rf"(?P<number>{WHOLE})\s(?P<symbol>\S+)")
QUANTITY = r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]{1,8})?"
RATE = re.compile("(?P<number>0|[1-9][0-9]?)%")


class Money(NamedTuple):
    """The total with its currency as it is printed, which every other amount repeats."""

    amount: Decimal
    symbol: str

    def parse(self, text: str) -> Decimal | None:
        """Understands another amount."""
        other = parse_money(text)
        return other.amount if other and other.symbol == self.symbol else None


def parse_quantity(text: str) -> Decimal | None:
    """Understands the number of a quantity."""
    return Decimal(text) if re.fullmatch(QUANTITY, text) else None


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate in percent."""
    match = RATE.fullmatch(text)
    return Decimal(match["number"]) if match else None


def parse_code(text: str) -> str | None:
    """Understands the code of an exemption."""
    return text if text.isalpha() and text.isupper() else None


def parse_money(text: str) -> Money | None:
    """Understands an amount, if its currency is known and can be printed without decimals."""
    match = AMOUNT.fullmatch(text)
    currency = find_currency(match["symbol"]) if match else None
    if match is None or currency is None or 0 not in list_possible_decimals(currency):
        return None
    digits = "".join(match["number"].split())
    return Money(Decimal(digits), match["symbol"])
