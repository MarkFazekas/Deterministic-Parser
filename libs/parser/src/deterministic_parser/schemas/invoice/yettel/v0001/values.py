"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.money import SYMBOL

if TYPE_CHECKING:
    from datetime import date

# Every amount has two decimals, whatever the currency is.
DECIMALS = 2
# The first page has a space between the thousands, and the appendix has none. A number in the other form can be two.
GROUPED = "-?(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*),[0-9]{2}"
PLAIN = "-?(?:0|[1-9][0-9]*),[0-9]{2}"
UNIT_PRICE = "(?:0|[1-9][0-9]*),[0-9]{2,6}"
QUANTITY = "(?:0|[1-9][0-9]*)(?:,[0-9]{1,6})?"
# The end of a quantity such as "07/28", which is seven days of a month with 28.
MONTH = "/(?:28|29|30|31)"
RATE = "(?:0|[1-9][0-9]?)(?:,[0-9]{1,3})?"
# How the numbers of invoices and customers usually look. Letters stand only in front of the digits of a part, so that a
# word that touches a number is noticed.
USUAL_CODE = "(?:[A-Z]+[/-])?(?:[A-Z]*[0-9]+[/-])*[A-Z]*[0-9]+"
MONEY = re.compile(f"(?P<number>{GROUPED}) (?P<symbol>{SYMBOL})")
DATE = "(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})[.]"
# The sentence below the balance can leave out the last point.
SHORT_DATE = r"[0-9]{4}[.][0-9]{2}[.][0-9]{2}(?:[.]|(?![0-9]))"
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"
SOME_YEAR = 2000
CODE = r"(?=.*[0-9])[^\W_]+(?:[-/][^\W_]+)*"
PHONE_NUMBER = "[0-9]+(?:-[0-9]+)*"
CLASSIFICATION = r"[^\W\d_]+ [0-9]+(?:[.][0-9]+)*"
UNIT = r"[^\W\d_]+(?: [^\W\d_]+)?"
METHOD = r"[^\W\d_][^\d:]*"


class Money(NamedTuple):
    """The amount to pay with its currency as it is printed, which stands behind the labels of all amounts."""

    amount: Decimal
    symbol: str


def parse_total(text: str) -> Money | None:
    """Understands the amount to pay, such as "12 480,00 Ft", if its currency can have two decimals."""
    match = MONEY.fullmatch(text)
    if match is None:
        return None
    currency = find_currency(match["symbol"])
    if currency is None or DECIMALS not in list_possible_decimals(currency):
        return None
    return Money(_convert(match["number"]), match["symbol"])


def parse_grouped(text: str) -> Decimal | None:
    """Understands an amount of the first page, such as "12 480,00"."""
    return _parse(GROUPED, text)


def parse_amount(text: str) -> Decimal | None:
    """Understands an amount of the appendix, such as "12480,00"."""
    return _parse(PLAIN, text)


def parse_unit_price(text: str) -> Decimal | None:
    """Understands the price of a unit or of a month."""
    return _parse(UNIT_PRICE, text)


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity, but not the days of a month."""
    return _parse(QUANTITY, text)


def parse_month(text: str) -> int | None:
    """Understands the days of a month behind those that count, such as "/30"."""
    is_month = re.fullmatch(MONTH, text) is not None
    return int(text[1:]) if is_month else None


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate without the sign behind it."""
    return _parse(RATE, text)


def parse_count(text: str) -> int | None:
    """Understands a number of calls."""
    return int(text) if re.fullmatch("[1-9][0-9]*", text) else None


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.09."."""
    return make_date(re.fullmatch(DATE, text))


def parse_short_date(text: str) -> date | None:
    """Understands a date that may have no last point."""
    return parse_date(f"{text.removesuffix('.')}.")


def parse_days(text: str) -> str | None:
    """Accepts a period such as "05.06. - 05.19.". The layout prints no year, which can be that before the invoice."""
    days = text.split(" - ")
    dates = [parse_date(f"{SOME_YEAR}.{day}") for day in days]
    return text if len(dates) == 2 and all(dates) else None  # noqa: PLR2004 -- the first and the last day


def parse_code(text: str) -> str | None:
    """Understands the number of an invoice or a customer: one word with a digit, which is no date."""
    is_date = re.fullmatch(ANY_DATE, text) is not None
    return text if re.fullmatch(CODE, text) and not is_date else None


def parse_phone_number(text: str) -> str | None:
    """Understands a phone number with hyphens."""
    return text if re.fullmatch(PHONE_NUMBER, text) else None


def parse_classification(text: str) -> str | None:
    """Understands the code of a service, such as "CPA 00.14.20"."""
    return text if re.fullmatch(CLASSIFICATION, text) else None


def parse_unit(text: str) -> str | None:
    """Understands a unit, which is one word or two."""
    return text if re.fullmatch(UNIT, text) else None


def parse_method(text: str) -> str | None:
    """Understands a way of payment, which has only words."""
    return text if re.fullmatch(METHOD, text) else None


def _parse(form: str, text: str) -> Decimal | None:
    return _convert(text) if re.fullmatch(form, text) else None


def _convert(number: str) -> Decimal:
    return Decimal(number.replace(" ", "").replace(",", "."))
