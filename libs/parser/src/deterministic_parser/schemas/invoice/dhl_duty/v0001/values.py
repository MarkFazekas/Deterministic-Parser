"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import CODES
from deterministic_parser.schemas.dates import make_date

if TYPE_CHECKING:
    from datetime import date

WHOLE = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)"
# Every amount and rate has two decimals, whatever the currency is. No document has a negative one.
AMOUNT = re.compile(rf"{WHOLE}[.][0-9]{{2}}")
UNIT_PRICE = re.compile(rf"{WHOLE}[.][0-9]{{2,6}}")
QUANTITY = re.compile(rf"{WHOLE}(?:[.][0-9]{{1,6}})?")
DATE = re.compile("(?P<day>[0-9]{2})/(?P<month>[0-9]{2})/(?P<year>[0-9]{4})")
ANY_DATE = re.compile(r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}")
# One word in capitals, such as "WALK-IN".
CODE = re.compile("[A-Z0-9]+(?:[-/][A-Z0-9]+)*")
WEBSITE = re.compile(r"(?:https?://)?[\w-]+(?:[.][\w-]+)*[.][a-z]{2,}(?:/\S*)?")
IATA_CODE = re.compile("[A-Z]{3}")
WAYBILL_NUMBER = re.compile("[0-9]+")
METHOD = re.compile("[^0-9:]+")


def parse_amount(text: str) -> Decimal | None:
    """Understands an amount or a rate such as "1,249.50"."""
    return _parse_number(AMOUNT, text)


def parse_unit_price(text: str) -> Decimal | None:
    """Understands a unit price, which can have more decimals than an amount."""
    return _parse_number(UNIT_PRICE, text)


def parse_quantity(text: str) -> Decimal | None:
    """Understands a quantity such as "3" and "12.5"."""
    return _parse_number(QUANTITY, text)


def parse_date(text: str) -> date | None:
    """Understands a date such as "18/03/2027"."""
    return make_date(DATE.fullmatch(text))


def parse_code(text: str) -> str | None:
    """Understands a code, which can be without a digit."""
    if ANY_DATE.fullmatch(text):
        return None
    return text if CODE.fullmatch(text) else None


def parse_name(text: str) -> str | None:
    """Understands a name, which has a letter."""
    return text if any(map(str.isalpha, text)) else None


def parse_number(text: str) -> str | None:
    """Understands the number of a document or a party: a code with a digit."""
    return parse_code(text) if re.search("[0-9]", text) else None


def parse_waybill_number(text: str) -> str | None:
    """Understands the number of a waybill, which has only digits."""
    return text if WAYBILL_NUMBER.fullmatch(text) else None


def parse_iata_code(text: str) -> str | None:
    """Understands the code of an airport."""
    return text if IATA_CODE.fullmatch(text) else None


def parse_website(text: str) -> str | None:
    """Understands a web address."""
    return text if WEBSITE.fullmatch(text) else None


def parse_currency(text: str) -> str | None:
    """Understands an ISO 4217 code."""
    return text if text in CODES else None


def _parse_number(form: re.Pattern[str], text: str) -> Decimal | None:
    if form.fullmatch(text) is None:
        return None
    return Decimal(text.replace(",", ""))
