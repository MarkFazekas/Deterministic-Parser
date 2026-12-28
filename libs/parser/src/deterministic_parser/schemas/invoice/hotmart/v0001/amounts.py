"""Understands the numbers of the layout, such as `€ 1,234.50`. What is not certain is nothing."""

import re
from decimal import Decimal
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.money import SYMBOL
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Frame

# Thousands are always separated.
NUMBER = "-?(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
MONEY = re.compile(f"(?P<symbol>{SYMBOL}) (?P<number>{NUMBER})")
PERCENTAGE = re.compile(f"(?P<number>{NUMBER})%")
# If the symbol does not say which currency it is, such as "$" and the yen sign.
POSSIBLE_DECIMALS = (0, 2)
# With a point before three digits, nobody knows whether they are thousands.
DOUBTFUL_DECIMALS = 3
# In units of the font size.
DIGIT = 0.556
MARK = 0.278


class Money(NamedTuple):
    """An amount after its currency symbol or code."""

    symbol: str
    amount: Decimal


class Style(NamedTuple):
    """How the document prints amounts: its symbol, and the decimals of a rounded amount."""

    symbol: str
    decimals: int

    def parse_rounded(self, text: str) -> Decimal | None:
        """Understands a rounded amount."""
        amount = self.parse_price(text)
        if amount is None or count_decimals(amount) != self.decimals:
            return None
        return amount

    def parse_price(self, text: str) -> Decimal | None:
        """Understands a unit price, which can have more decimals."""
        money = _parse_money(text)
        if money is None or money.symbol != self.symbol:
            return None
        return money.amount if count_decimals(money.amount) >= self.decimals else None

    def is_doubtful(self, unit_price: Decimal, quantity: Decimal) -> bool:
        """Tells whether a point before three digits may separate thousands."""
        is_unusual = self.decimals != DOUBTFUL_DECIMALS and count_decimals(unit_price) == DOUBTFUL_DECIMALS
        return is_unusual or count_decimals(quantity) == DOUBTFUL_DECIMALS


def find_style(total: str) -> Style | None:
    """Finds the style by the total, or nothing if the total is not clear."""
    money = _parse_money(total)
    if money is None:
        return None
    decimals = count_decimals(money.amount)
    currency = find_currency(money.symbol)
    possible = list_possible_decimals(currency) if currency else POSSIBLE_DECIMALS
    return Style(money.symbol, decimals) if decimals in possible else None


def parse_number(text: str) -> Decimal | None:
    """Understands a number such as `1,249.5`."""
    return _to_decimal(text) if re.fullmatch(NUMBER, text) else None


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `8.25%`."""
    match = PERCENTAGE.fullmatch(text)
    return _to_decimal(match["number"]) if match else None


def join_number(frame: Frame, lines: Sequence[Text], width: float) -> str:
    """Joins a number that was too long for its column, or returns nothing if a line had space for the next letter."""
    first, *others = lines
    if not others:
        return first.text
    if first.search("[0-9]"):
        return _join_digits(frame, lines, width)
    # The symbol stands alone if the number does not fit beside it.
    needed = frame.measure_width(first) + MARK * _get_size(frame, first)
    if needed + frame.measure_width(others[0]) <= width:
        return ""
    digits = _join_digits(frame, others, width)
    return f"{first.text} {digits}"


def _join_digits(frame: Frame, lines: Sequence[Text], width: float) -> str:
    """Joins the digits, if each line but the last one is full."""
    for before, after in pairwise(lines):
        letter = DIGIT if after.text[0].isdecimal() else MARK
        needed = frame.measure_width(before) + letter * _get_size(frame, after)
        if needed <= width:
            return ""
    return "".join(line.text for line in lines)


def _get_size(frame: Frame, line: Text) -> float:
    return line.size / frame.scale


def _parse_money(text: str) -> Money | None:
    match = MONEY.fullmatch(text)
    if match is None:
        return None
    symbol, number = match.group("symbol", "number")
    return Money(symbol, _to_decimal(number))


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(",", ""))
