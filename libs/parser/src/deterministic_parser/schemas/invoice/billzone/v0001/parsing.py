"""Understands the numbers, dates and codes of the layout, such as `14,700.00`, `20% (K1)` and `2027. Mar 09.`."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from datetime import date

# The thousands are always apart. No document has a negative number.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]{1,6})?"
TOTAL = re.compile(rf"(?P<number>{NUMBER}) (?P<currency>[A-Z]{{3}})")
RATE = re.compile(r"(?P<rate>(?:0|[1-9][0-9]?)(?:[.][0-9]{1,2})?)%(?: \((?P<code>[A-Z]{1,3}[0-9]?)\))?")
DATE = re.compile(r"(?P<year>[0-9]{4})\. (?P<month>[A-Z][a-z]{2}) (?P<day>[0-9]{2})\.")
CODE = re.compile(r"(?=\S*[0-9])[^\W_][\w./-]*")
VAT_ID = re.compile("[A-Z]{2}[A-Z0-9]*[0-9][A-Z0-9]*")
# A shorter one is no number of a company.
COMPANY_NUMBER = re.compile("[A-Z]{0,3}[0-9][0-9-]{6,}[0-9]")
DATE_NUMBER = re.compile("[0-9]{4}[./-][0-9]{1,2}[./-][0-9]{1,2}[.]?|[0-9]{1,2}[./-][0-9]{1,2}[./-][0-9]{4}")
WEBSITE = re.compile(r"(?:https?://)?[^\W_][\w-]*(?:\.[\w-]+)*\.[^\W\d_]{2,}(?:/\S*)?")
UNIT = re.compile(r"[^\W\d_][^\s:]*")
METHOD = re.compile(r"[^\W\d_][^\d:]*")
# All amounts of the items have as many, whatever the currency is.
ITEM_DECIMALS = 2


class Money(NamedTuple):
    """The amount to pay. All sums have as many decimals as it."""

    amount: Decimal
    currency: str

    @property
    def decimals(self) -> int:
        """The number of decimals to which the sums are rounded."""
        return count_decimals(self.amount)

    def parse(self, text: str) -> Decimal | None:
        """Understands another sum of the document."""
        return _parse_rounded(text, self.decimals)


class Rate(NamedTuple):
    """A rate of the VAT in percent, with the code behind it."""

    percentage: Decimal
    code: str | None


def parse_number(text: str) -> Decimal | None:
    """Understands a number."""
    is_number = re.fullmatch(NUMBER, text)
    return Decimal(text.replace(",", "")) if is_number else None


def parse_amount(text: str) -> Decimal | None:
    """Understands an amount of an item."""
    return _parse_rounded(text, ITEM_DECIMALS)


def parse_total(text: str) -> Money | None:
    """Understands the amount to pay, if its currency can have its number of decimals."""
    match = TOTAL.fullmatch(text)
    amount = parse_number(match["number"]) if match else None
    if match is None or amount is None:
        return None
    currency = find_currency(match["currency"])
    if currency is None or count_decimals(amount) not in list_possible_decimals(currency):
        return None
    return Money(amount, currency)


def parse_rate(text: str) -> Rate | None:
    """Understands a rate."""
    match = RATE.fullmatch(text)
    if match is None:
        return None
    return Rate(Decimal(match["rate"]), match["code"])


def parse_date(text: str) -> date | None:
    """Understands a date with the short English name of a month, which the layout prints in every language."""
    return make_date(DATE.fullmatch(text))


def parse_code(text: str) -> str | None:
    """Understands a number that may have letters. It has no space, and it is no date."""
    is_code = CODE.fullmatch(text) and not DATE_NUMBER.fullmatch(text)
    return text if is_code else None


def parse_company_number(text: str) -> str | None:
    """Understands a number of a company, such as `00000063-0-00` and `EX00000063`."""
    return parse_code(text) if COMPANY_NUMBER.fullmatch(text) else None


def parse_vat_id(text: str) -> str | None:
    """Understands a VAT number, which starts with the code of a country."""
    return text if VAT_ID.fullmatch(text) else None


def parse_method(text: str) -> str | None:
    """Understands a way of payment, which has only words. A date or an amount there means something else."""
    return text if METHOD.fullmatch(text) else None


def parse_website(text: str) -> str | None:
    """Understands the address of a website."""
    return text if WEBSITE.fullmatch(text) else None


def parse_unit(text: str) -> str | None:
    """Understands a unit, which is a single word, so that no second one behind it is taken for a part of it."""
    return text if UNIT.fullmatch(text) else None


def _parse_rounded(text: str, decimals: int) -> Decimal | None:
    number = parse_number(text)
    if number is None or count_decimals(number) != decimals:
        return None
    return number
