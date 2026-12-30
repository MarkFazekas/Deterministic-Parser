"""Knows the forms of the numbers, dates and codes of the layout, so that no other text is taken for one."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.unusual_numbers import CODE_FORM

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from datetime import date

    type Parse = Callable[[str], Decimal | None]

# Every amount has two decimals, and its thousands are apart.
DECIMALS = 2
GROUPS = r"(?:0|[1-9][0-9]{0,2}(?:\s[0-9]{3})*)"
AMOUNT = f"-?{GROUPS},[0-9]{{2}}"
RATE = "(?:0|[1-9][0-9]?)(?:,[0-9]{1,3})?"
QUANTITY = r"[1-9][0-9]{0,2}(?:\s[0-9]{3})*"
# That of an offer.
PRICE = "[1-9][0-9]*,[0-9]{2}"
WARRANTY = "[0-9]{1,3}(?:/[0-9]{1,3})?"
MONEY = re.compile(rf"(?P<amount>{AMOUNT}) (?P<currency>[A-Z]{{3}})")
YEAR_FIRST = re.compile("(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})")
# Only the date of the original invoice on a credit note is written like this.
DAY_FIRST = re.compile("(?P<day>[0-9]{2})[.](?P<month>[0-9]{2})[.](?P<year>[0-9]{4})")
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"
NOT_DATE = f"(?!{ANY_DATE}$)"
# It has a digit. Letters can stand apart before it, as in "BIRD 27/0420".
NUMBER = rf"{NOT_DATE}(?:[A-Z]+ )?(?=\S*[0-9])[^\W_]+(?:[-/][^\W_]+)*"
IBAN = "(?=(?: ?[0-9A-Z]){15,34}$)[A-Z]{2}[0-9]{2}(?: ?[0-9A-Z]{2,})+"
BIC = "[A-Z]{4,6}[0-9A-Z]{2,4}(?:[0-9A-Z]{3})?"
ACCOUNT = "[0-9]{8}(?:-[0-9]{8}){1,2}"
PHONE = r"(?=(?:\D*[0-9]){6})[+0-9()/-]+(?: [0-9()/-]+)*"
EMAIL = r"[^\s@:,]+@[^\s@:,]+[.][^\s@:,]+"
WEBSITE = r"(?:https?://)?[^\s@:,/]+[.][^\s@:,]+"
# The usual forms.
USUAL_REGISTRATION = "[0-9]{10}|[0-9]{2}-[0-9]{2}-[0-9]{6}"
USUAL_TAX = "[0-9]{8}-[0-9]-[0-9]{2}"
USUAL_VAT = "[A-Z]{2}[0-9]{8}"
USUAL_IBAN = "[A-Z]{2}[0-9]{26}"
USUAL_PHONE = "[+][0-9]{11,12}|[0-9]{2}-[0-9]-[0-9]{3}-[0-9]{4}"
USUAL_REFERENCE = "[0-9]{5}|[0-9]{10}"
USUAL_NUMBER = f"(?:[A-Z]+ )?(?:{CODE_FORM})"
USUAL_BIC = "[A-Z]{6}[0-9A-Z]{2}(?:[0-9A-Z]{3})?"
USUAL_POSTAL_CODE = "[0-9]{4,5}"
CONTACT = f"{WEBSITE}|{EMAIL}"
POSTAL_CODE = "(?=.*[0-9])[0-9A-Z]+(?:[ -][0-9A-Z]+)?"


class Money(NamedTuple):
    """An amount with its currency."""

    amount: Decimal
    currency: str


def fits(pattern: str, text: str) -> bool:
    """Tells whether a whole text has a form."""
    return re.fullmatch(pattern, text) is not None


def convert(pattern: str) -> Callable[[str], str | None]:
    """Makes a function that returns a text if it has a form. A line break in the text becomes a space."""

    def check(text: str) -> str | None:  # noqa: WPS430 -- it needs the pattern
        joined = " ".join(text.split())
        return joined if fits(pattern, joined) else None

    return check


def parse_number(pattern: str) -> Parse:
    """Makes a function that understands a number of a form."""

    def parse(text: str) -> Decimal | None:  # noqa: WPS430 -- it needs the pattern
        if not fits(pattern, text):
            return None
        return Decimal("".join(text.split()).replace(",", "."))

    return parse


def parse_all(parse: Parse, texts: Iterable[str]) -> list[Decimal]:
    """Understands some numbers, or none of them if one is wrong."""
    numbers = list(map(parse, texts))
    known = [number for number in numbers if number is not None]
    return known if len(known) == len(numbers) else []


parse_amount = parse_number(AMOUNT)
parse_rate = parse_number(RATE)
parse_quantity = parse_number(QUANTITY)
parse_price = parse_number(PRICE)


def parse_percent(text: str) -> Decimal | None:
    """Understands a rate with its sign, such as `27 %`."""
    rate, sign, rest = text.partition(" %")
    return parse_rate(rate) if sign and not rest else None


def parse_money(text: str) -> Money | None:
    """Understands an amount with a currency that can have two decimals."""
    match = MONEY.fullmatch(text)
    amount = parse_amount(match["amount"]) if match else None
    currency = find_currency(match["currency"]) if match else None
    if amount is None or currency is None or DECIMALS not in list_possible_decimals(currency):
        return None
    return Money(amount, currency)


def parse_date(text: str) -> date | None:
    """Understands a date such as `2031.06.03`."""
    return make_date(YEAR_FIRST.fullmatch(text))


def parse_original_date(text: str) -> date | None:
    """Understands the date of the original invoice on a credit note, such as `03.06.2031`."""
    return make_date(DAY_FIRST.fullmatch(text))
