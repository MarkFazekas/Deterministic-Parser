"""Understands the numbers of the layout, such as `-$1,234.50`."""

import re
from decimal import Decimal
from typing import NamedTuple

from deterministic_parser.schemas.currencies import CODES, count_usual_decimals, find_currency, list_possible_decimals
from deterministic_parser.schemas.money import SIGN
from deterministic_parser.schemas.sums import count_decimals

# Thousands are always separated.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
# The sign comes first, then a code with a space or a symbol without one.
# spell-checker:disable-next-line -- the codes of the two francs are no words
SYMBOL = rf"[A-Z]{{3}}(?=\s)|F\s?CFA(?=\s)|FCFA(?=\s)|CFPF(?=\s)|[A-Z]{{0,3}}{SIGN}(?=[0-9])"
AMOUNT = rf"-?(?:{SYMBOL})\s?{NUMBER}"
MONEY = re.compile(rf"(?P<minus>-?)(?P<symbol>{SYMBOL})\s?(?P<number>{NUMBER})")
# The amount at the end of a line.
LAST_AMOUNT = rf"(?:(?<=\s)|^){AMOUNT}$"
QUANTITY = rf"^-?{NUMBER}(?=\s|$)"
# These signs stand for several currencies, whose amounts all have two decimals, except for some that are rarely used.
USUAL_SIGNS = frozenset(("$", "\N{POUND SIGN}"))


class Money(NamedTuple):
    """An amount and its currency as it is printed."""

    symbol: str
    amount: Decimal

    @property
    def decimals(self) -> int:
        """The number of printed decimals."""
        return count_decimals(self.amount)

    @property
    def is_rounded(self) -> bool:
        """Tells whether it has decimals that its currency can have, so that `$1.234` is not taken for an amount."""
        currency = find_currency(self.symbol)
        if currency:
            return self.decimals in list_possible_decimals(currency)
        has_none = self.decimals == 0 and self.symbol not in USUAL_SIGNS
        return has_none or self.decimals == count_usual_decimals(None)


def parse_number(text: str) -> Decimal:
    """Understands a number such as `1,249.5`."""
    return Decimal(text.replace(",", ""))


def parse_money(text: str) -> Money | None:
    """Understands an amount with any number of decimals."""
    match = MONEY.fullmatch(text)
    if match is None:
        return None
    symbol, minus, number = match.group("symbol", "minus", "number")
    # Three letters are a code, and any others are a symbol.
    if re.fullmatch("[A-Z]{3}", symbol) and symbol not in CODES:
        return None
    return Money(symbol, parse_number(f"{minus}{number}"))


def parse_amount(text: str) -> Decimal | None:
    """Understands an amount, and leaves out its currency."""
    money = parse_money(text)
    return money.amount if money else None
