"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.money import SYMBOL
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date

# Such as "-12 640.50".
NUMBER = r"-?(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*)(?:[.][0-9]+)?"
MONEY = re.compile(f"(?P<number>{NUMBER}) (?P<symbol>{SYMBOL})")
CURRENCY = re.compile(r"[A-Z]{3}|\W")
RATE = re.compile(r"(?P<number>(?:0|[1-9][0-9]{0,2})(?:[.][0-9]{1,6})?) %")
# A code that says why there is no VAT, and what it stands for.
CODE = r"[^\W\d_][\w.-]*"
MEANING = r"(?<= )\([^():]+\)$"
DATE = "(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})"
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"
DOCUMENT_NUMBER = r"(?=.*[0-9])[^\W_]+(?:[-/][^\W_]+)*"
# A quantity and a unit price have at least two decimals, whatever the currency is.
EXACT_DECIMALS = range(2, 7)
# If the currency is not certain.
USUAL_DECIMALS = (0, 2)
WHOLE = 100


class Money(NamedTuple):
    """The amount payable with its currency as it is printed, which tells the decimals of all other amounts."""

    amount: Decimal
    symbol: str

    @property
    def decimals(self) -> int:
        """The number of decimals that every amount of the document has, but not the unit prices."""
        return count_decimals(self.amount)

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount without a currency."""
        number = _parse_number(text)
        if number is None:
            return None
        return number if count_decimals(number) == self.decimals else None

    def parse_with_symbol(self, text: str) -> Decimal | None:
        """Understands an amount with the same currency behind it."""
        match = MONEY.fullmatch(text)
        if match is None or match["symbol"] != self.symbol:
            return None
        return self.parse(match["number"])


def parse_total(text: str) -> Money | None:
    """Understands the amount payable, if its currency can have its number of decimals."""
    match = MONEY.fullmatch(text)
    amount = _parse_number(match["number"]) if match else None
    if match is None or amount is None:
        return None
    money = Money(amount, match["symbol"])
    return money if money.decimals in _list_decimals(money.symbol) else None


def parse_exact(text: str) -> Decimal | None:
    """Understands a quantity or a unit price."""
    number = _parse_number(text)
    return number if number is not None and count_decimals(number) in EXACT_DECIMALS else None


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate such as "5.5 %"."""
    match = RATE.fullmatch(text)
    rate = Decimal(match["number"]) if match else None
    return rate if rate is not None and rate <= WHOLE else None


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027-03-09"."""
    return make_date(re.fullmatch(DATE, text))


def parse_code(text: str) -> str | None:
    """Understands the number of a document or a party: one word with a digit, which is no date."""
    is_date = re.fullmatch(ANY_DATE, text) is not None
    return text if re.fullmatch(DOCUMENT_NUMBER, text) and not is_date else None


def leave_out_brackets(text: str) -> str:
    """Returns what stands in brackets, also if a line breaks there."""
    return text.strip("()").strip()


def _parse_number(text: str) -> Decimal | None:
    if re.fullmatch(NUMBER, text) is None:
        return None
    number = Decimal(text.replace(" ", ""))
    # A minus before zero is never printed.
    return None if number == 0 and text.startswith("-") else number


def _list_decimals(symbol: str) -> Sequence[int]:
    currency = find_currency(symbol)
    if currency:
        return list_possible_decimals(currency)
    # A word such as "Paid" is no currency.
    return () if CURRENCY.fullmatch(symbol) is None else USUAL_DECIMALS
