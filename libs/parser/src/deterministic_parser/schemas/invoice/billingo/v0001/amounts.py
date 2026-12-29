"""Understands the numbers of the layout, such as `613,7795 Ft`, `2,5 days` and `96 479 Ft`.

Three digits before the comma always have a gap before them if there are more, so a number without one, or with one at
another place, is none. The comma is the decimal sign, so `1,000` is `1`.
"""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence

NUMBER = r"-?(?:0|[1-9][0-9]{0,2}(?:\s[0-9]{3})*)(?:,[0-9]{1,8})?"
AMOUNT = re.compile(rf"(?P<number>{NUMBER})\s(?P<symbol>[^\W\d_]+|[^\w\s.,-])")
RATE = re.compile(r"(?P<number>[1-9]?[0-9](?:,[0-9]{1,2})?) ?%")
CURRENCY = re.compile(r"[A-Z]{3}|\W")
# If the currency is not certain.
USUAL_DECIMALS = (0, 2)
# The amounts of the rows are rounded to these in every currency, and lose their zeros at the end in some.
ROW_DECIMALS = 2


class Money(NamedTuple):
    """The total with its currency as it is printed, which every other amount repeats."""

    amount: Decimal
    symbol: str

    @property
    def decimals(self) -> int:
        """The number of decimals of all totals, but not of the rows."""
        return count_decimals(self.amount)

    def parse_total(self, text: str) -> Decimal | None:
        """Understands another total."""
        number = self.parse_price(text)
        if number is None or count_decimals(number) != self.decimals:
            return None
        return number

    def parse_row(self, text: str) -> Decimal | None:
        """Understands the amount of a row."""
        number = self.parse_price(text)
        if number is None or count_decimals(number) > ROW_DECIMALS:
            return None
        return number

    def parse_price(self, text: str) -> Decimal | None:
        """Understands a unit price, which can have more decimals."""
        match = AMOUNT.fullmatch(text)
        if match is None or match["symbol"] != self.symbol:
            return None
        return parse_number(match["number"])


def parse_number(text: str) -> Decimal | None:
    """Understands a number."""
    if re.fullmatch(NUMBER, text) is None:
        return None
    return Decimal("".join(text.split()).replace(",", "."))


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate in percent."""
    match = RATE.fullmatch(text)
    return parse_number(match["number"]) if match else None


def parse_code(text: str) -> str | None:
    """Understands the code of an exemption."""
    return text if text.isalpha() and text.isupper() else None


def parse_money(text: str) -> Money | None:
    """Understands the total above the table, if its currency can have its number of decimals."""
    match = AMOUNT.fullmatch(text)
    amount = parse_number(match["number"]) if match else None
    if match is None or amount is None:
        return None
    money = Money(amount, match["symbol"])
    return money if money.decimals in _list_decimals(money.symbol) else None


def _list_decimals(symbol: str) -> Sequence[int]:
    currency = find_currency(symbol)
    if currency:
        return list_possible_decimals(currency)
    # A word such as "Paid" is no currency.
    return () if CURRENCY.fullmatch(symbol) is None else USUAL_DECIMALS
