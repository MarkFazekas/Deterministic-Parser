"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.money import SYMBOL

if TYPE_CHECKING:
    from datetime import date

WHOLE = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)"
# Every amount of the originals and the samples has two decimals, and none is negative. So nothing else is read.
AMOUNT = rf"{WHOLE}[.][0-9]{{2}}"
# A quantity and a unit price can have more.
NUMBER = rf"{WHOLE}[.][0-9]{{2,6}}"
MONEY = re.compile(f"(?P<amount>{AMOUNT}) (?P<symbol>{SYMBOL})")
CURRENCY = re.compile(r"[A-Z]{3}|\W")
RATE = re.compile("(?P<rate>(?:0|[1-9][0-9]{0,2})(?:[.][0-9]{1,6})?)%")
DATE = re.compile("(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})")
ANY_DATE = re.compile(r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?")
# One word with a digit.
CODE = re.compile(r"(?=.*[0-9])[^\W_]+(?:[-/.][^\W_]+)*")
# Such as "614/2027". Another number of an invoice is read with a warning.
USUAL_NUMBER = "[0-9]+/[0-9]{4}"
# A payment method, such as "Transfer within 30 days". A number at its end is a text of its own.
METHOD = re.compile(r"[^\W\d_][^0-9:]*(?:\s[0-9]{1,3}\s[^\W\d_][^0-9:]*)?")
# Such as "pcs". A number in it is a text of its own, and so is a second label.
UNIT = re.compile(r"[^\W\d_](?:(?!\s[0-9])[^:])*")
DECIMALS = 2
WHOLE_RATE = 100


class Money(NamedTuple):
    """The amount payable with its currency as it is printed."""

    amount: Decimal
    symbol: str


def parse_money(text: str) -> Money | None:
    """Understands the amount payable, if its currency has two decimals."""
    match = MONEY.fullmatch(text)
    if match is None or not _has_two_decimals(match["symbol"]):
        return None
    return Money(_to_decimal(match["amount"]), match["symbol"])


def parse_amount(text: str) -> Decimal | None:
    """Understands an amount such as "1,249.50"."""
    return _to_decimal(text) if re.fullmatch(AMOUNT, text) else None


def parse_number(text: str) -> Decimal | None:
    """Understands a quantity or a unit price, such as "2.00" and "17.445"."""
    return _to_decimal(text) if re.fullmatch(NUMBER, text) else None


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate such as "5%"."""
    match = RATE.fullmatch(text)
    rate = _to_decimal(match["rate"]) if match else None
    return rate if rate is not None and rate <= WHOLE_RATE else None


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.09"."""
    return make_date(DATE.fullmatch(text))


def parse_code(text: str) -> str | None:
    """Understands a number of a document, a customer or an item, which is no date.

    A long one is broken over two lines, but has no gap otherwise.
    """
    code = text.replace("\n", "")
    if ANY_DATE.fullmatch(code):
        return None
    return code if CODE.fullmatch(code) else None


def parse_unit(text: str) -> str | None:
    """Understands a unit."""
    return text if UNIT.fullmatch(text) else None


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(",", ""))


def _has_two_decimals(symbol: str) -> bool:
    """Tells whether a symbol is one of a currency with two decimals."""
    currency = find_currency(symbol)
    if currency:
        return DECIMALS in list_possible_decimals(currency)
    # A word such as "Paid" is no currency.
    return CURRENCY.fullmatch(symbol) is not None
