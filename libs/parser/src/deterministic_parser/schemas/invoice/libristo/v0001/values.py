"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.money import SYMBOL
from deterministic_parser.schemas.sums import ZERO

if TYPE_CHECKING:
    from datetime import date

# Such as "12 640". No break may be in it.
WHOLE = "(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*)"
# Every amount has two decimals, whatever its currency is.
MONEY = re.compile(f"(?P<number>-?{WHOLE},[0-9]{{2}}) (?P<symbol>{SYMBOL})")
CURRENCY = re.compile(r"[A-Z]{3}|\W")
DECIMALS = 2
# Three decimals can be thousands, so nobody knows what "1,000" is.
QUANTITY = f"{WHOLE}(?:,[0-9]{{1,2}})?"
# No document has another rate, so nothing tells what the amounts and the total would mean then.
ZERO_RATE = "0 %"
EXCHANGE_RATE = re.compile(f"(?P<rate>[0-9]+[.][0-9]{{6}}) (?P<to>{SYMBOL}) / 1 (?P<of>{SYMBOL})")
DATE = "(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})"
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"
CODE = "(?=.*[0-9])[0-9A-Z]+(?:-[0-9A-Z]+)*"
# The digits of a book number, of which the last one proves the others.
BOOK_LENGTH = 13
TEN = 10


class Money(NamedTuple):
    """An amount with its currency as it is printed."""

    amount: Decimal
    symbol: str

    def parse_same(self, text: str) -> Decimal | None:
        """Understands an amount in the same currency."""
        money = parse_money(text)
        return money.amount if money and money.symbol == self.symbol else None


class ExchangeRate(NamedTuple):
    """What one unit of a currency is worth in another one."""

    rate: Decimal
    to_symbol: str
    of_symbol: str


def parse_money(text: str) -> Money | None:
    """Understands an amount such as "-1 250,00 Ft", if its currency can have two decimals."""
    match = MONEY.fullmatch(text)
    if match is None or not _has_two_decimals(match["symbol"]):
        return None
    amount = _to_decimal(match["number"])
    # The layout prints no sign before a zero.
    is_zero_signed = not amount and amount.is_signed()
    return None if is_zero_signed else Money(amount, match["symbol"])


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity such as "1" and "2,5"."""
    return _to_decimal(text) if re.fullmatch(QUANTITY, text) else None


def parse_vat_rate(text: str) -> Decimal | None:
    """Understands the only rate of the layout."""
    return ZERO if text == ZERO_RATE else None


def parse_exchange_rate(text: str) -> ExchangeRate | None:
    """Understands a rate such as "0.071200 EUR / 1 Ft", which has a decimal point unlike all other numbers."""
    match = EXCHANGE_RATE.fullmatch(text)
    if match is None:
        return None
    rate = Decimal(match["rate"])
    return ExchangeRate(rate, match["to"], match["of"])


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.09"."""
    return make_date(re.fullmatch(DATE, text))


def parse_code(text: str) -> str | None:
    """Understands the number of a document, a company or an order: one word with a digit, which is no date."""
    is_date = re.fullmatch(ANY_DATE, text) is not None
    return text if re.fullmatch(CODE, text) and not is_date else None


def is_book_number(code: str) -> bool:
    """Tells whether the last of 13 digits is the check digit of the others (ISBN-13)."""
    if len(code) != BOOK_LENGTH or not code.isdecimal():
        return False
    digits = [int(digit) for digit in code]
    usual = sum(digits[::2])
    weighed = 3 * sum(digits[1::2])
    return (usual + weighed) % TEN == 0


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(" ", "").replace(",", "."))


def _has_two_decimals(symbol: str) -> bool:
    currency = find_currency(symbol)
    if currency:
        return DECIMALS in list_possible_decimals(currency)
    # A word such as "Paid" is no currency.
    return CURRENCY.fullmatch(symbol) is not None
