"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.sums import count_decimals

if TYPE_CHECKING:
    from datetime import date

# Such as "-12 640,5". The layout prints no zero at the end of the decimals.
NUMBER = r"-?(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*)(?:,[0-9]*[1-9])?"
DURATION = "[0-9]+:[0-5][0-9]"
# One word, because another one behind it can be something else.
UNIT = r"[^\W\d_]+[.]?"
AMOUNT_DECIMALS = 2
# Of a unit price and a quantity.
PRICE_DECIMALS = 6
WHOLE = 100
DATE = r"(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})"
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}"
# Letters stand only before digits, so a word that touches the end is noticed.
CODE = "(?:[0-9A-Z]+[/-])*[A-Z]*[0-9]+"
TAX_NUMBER = "[0-9]{8}-[0-9]-[0-9]{2}(?:/[A-Z]{2}[0-9]{8})?"
BANK_ACCOUNT = "[0-9]{8}(?:-[0-9]{8}){1,2}"
PHONE = "[+(]?[0-9](?:[ ()/-]{0,2}[0-9])+"
EMAIL = r"[^\s@:,;]+@[^\s@:,;]+[.][^\s@:,;]+"
# A colon, a number of several digits, or a digit that touches a letter and can come from something else.
NO_NAME = r":|[0-9]{3}|[^\W\d_][0-9]|[0-9][^\W\d_]"
WEBSITE = r"(?:https?://)?[^\s@:,;]+[.][^\s@:,;]+"


def parse_amount(text: str) -> Decimal | None:
    """Understands an amount of money."""
    return _parse_number(text, AMOUNT_DECIMALS)


def parse_exact(text: str) -> Decimal | None:
    """Understands a unit price or a quantity, which can have more decimals."""
    return _parse_number(text, PRICE_DECIMALS)


def parse_rate(text: str) -> Decimal | None:
    """Understands a VAT rate without its sign."""
    rate = _parse_number(text, AMOUNT_DECIMALS)
    return rate if rate is not None and 0 <= rate <= WHOLE else None


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.09"."""
    return make_date(re.fullmatch(DATE, text))


def parse_code(text: str) -> str | None:
    """Understands the number of a document, a customer or a contract, which is never a date."""
    is_date = re.fullmatch(ANY_DATE, text) is not None
    return text if re.fullmatch(CODE, text) and not is_date else None


def parse_phone(text: str) -> str | None:
    """Understands a phone number."""
    return text if re.fullmatch(PHONE, text) else None


def parse_account(text: str) -> str | None:
    """Understands the number of a bank account, which has no label."""
    return text if re.fullmatch(BANK_ACCOUNT, text) or is_valid_iban(text) else None


def parse_tax_number(text: str) -> str | None:
    """Understands a tax number, also with the one for other countries behind it."""
    return text if re.fullmatch(TAX_NUMBER, text) else None


def parse_email(text: str) -> str | None:
    """Understands an e-mail address."""
    return text if re.fullmatch(EMAIL, text) else None


def parse_website(text: str) -> str | None:
    """Understands the address of a website."""
    return text if re.fullmatch(WEBSITE, text) else None


def parse_name(text: str) -> str | None:
    """Understands words such as the name of a bank, in which no label and no other number is hidden."""
    return text if re.search(NO_NAME, text) is None else None


def _parse_number(text: str, most_decimals: int) -> Decimal | None:
    # A minus before zero is never printed.
    if re.fullmatch(NUMBER, text) is None or text == "-0":
        return None
    number = Decimal(text.replace(" ", "").replace(",", "."))
    return number if count_decimals(number) <= most_decimals else None
