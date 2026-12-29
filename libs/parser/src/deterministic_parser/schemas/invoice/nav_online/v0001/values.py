"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import make_date

if TYPE_CHECKING:
    from datetime import date

# Such as "-12 640,50". A minus before zero is never printed.
NUMBER = r"-?(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*)(?:,(?P<decimals>[0-9]+))?"
MONEY = re.compile("(?P<number>.+) (?P<currency>[A-Z]{3})")
RATE = re.compile("(?P<number>.+)%")
CODE = re.compile("[A-Z]{2,}")
DATE = "(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})[.]"
ANY_DATE = "(?:[0-9]{4}[.-][0-9]{2}[.-][0-9]{2}|[0-9]{2}[.-][0-9]{2}[.-][0-9]{4})[.]?"
# A quantity and a unit price have at least this many decimals, whatever the currency is.
LEAST_IN_QUANTITY = 2


class VatRate(NamedTuple):
    """A rate in percent, or a code that says why there is none."""

    rate: Decimal | None
    code: str | None


class Period(NamedTuple):
    """The first and the last day."""

    start: date
    end: date


def parse_amount(text: str, decimals: int) -> Decimal | None:
    """Understands an amount, which always has all decimals of its currency."""
    return _parse_number(text, decimals, decimals)


def parse_quantity(text: str, least: int = LEAST_IN_QUANTITY) -> Decimal | None:
    """Understands a number that can have more decimals than the least."""
    return _parse_number(text, least, None)


def parse_money(text: str, currency: str, decimals: int) -> Decimal | None:
    """Understands an amount with the code of the currency behind it."""
    match = MONEY.fullmatch(text)
    if match is None or match["currency"] != currency:
        return None
    return parse_amount(match["number"], decimals)


def parse_vat_rate(text: str) -> VatRate | None:
    """Understands a rate such as "5,5%" or a code of capital letters."""
    if CODE.fullmatch(text):
        return VatRate(None, text)
    match = RATE.fullmatch(text)
    rate = _parse_number(match["number"], 0, None) if match else None
    if rate is None or rate < 0:
        return None
    return VatRate(rate, None)


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.09."."""
    return make_date(re.fullmatch(DATE, text))


def parse_period(text: str) -> Period | None:
    """Understands two dates with a hyphen between them."""
    first, _, last = text.partition("-")
    start, end = parse_date(first), parse_date(last)
    if start is None or end is None or start > end:
        return None
    return Period(start, end)


def parse_code(text: str) -> str | None:
    """Understands the number of a document or a party: one word with a digit, which is no date."""
    is_word = re.fullmatch(r"[^\s:]*[0-9][^\s:]*", text) is not None
    is_date = re.fullmatch(ANY_DATE, text) is not None
    return text if is_word and not is_date else None


def _parse_number(text: str, least: int, most: int | None) -> Decimal | None:
    match = re.fullmatch(NUMBER, text)
    if match is None:
        return None
    count = len(match["decimals"] or "")
    number = Decimal(text.replace(" ", "").replace(",", "."))
    is_right_length = count >= least and (most is None or count <= most)
    is_negative_zero = number == 0 and text.startswith("-")
    return number if is_right_length and not is_negative_zero else None
