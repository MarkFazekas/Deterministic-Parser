"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import CODES
from deterministic_parser.schemas.dates import make_date

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import date

# A point always stands between the thousands, and a comma before the decimals. No document has a negative number.
WHOLE = re.compile("0|[1-9][0-9]{0,2}(?:[.][0-9]{3})*")
NUMBER = re.compile(f"(?:{WHOLE.pattern})(?:,[0-9]{{1,6}})?")
RATE = re.compile("(?P<number>(?:0|[1-9][0-9]?)(?:,[0-9]{1,2})?) ?%")
# "1.000" is a thousand here, and one with three decimals in other countries. "1,000" is the opposite.
AMBIGUOUS = re.compile("[1-9][0-9]{0,2}[.,][0-9]{3}")
DATE = re.compile("(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})")
ANY_DATE = re.compile(r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}")
CODE = re.compile(r"[^\W_]+(?:[-/.][^\W_]+)*")
ACCOUNT = re.compile("[0-9]+(?:-[0-9]+)*")
SWIFT = re.compile("[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}(?:[A-Z0-9]{3})?")
IBAN = re.compile("[A-Z]{2}[0-9]{2}(?: ?[A-Z0-9]+)+")
# A way of payment has no digit and no colon.
METHOD = re.compile("[^0-9:]+")
# The usual forms. A number in another one is read with a warning.
DOMESTIC_ACCOUNT = "[0-9]{8}(?:-[0-9]{8}){1,2}"
COMPANY_FORM = "[0-9]{8}-[0-9]-[0-9]{2}"
EU_FORM = "[A-Z]{2}[0-9]{8}"
DIGITS = "[0-9]+"
LETTERS = "[A-Z]+"


def parse_number(text: str) -> Decimal | None:
    """Understands a quantity or a price such as "1.249,5"."""
    if NUMBER.fullmatch(text) is None:
        return None
    return Decimal(text.replace(".", "").replace(",", "."))


def parse_whole(text: str) -> Decimal | None:
    """Understands a number without decimals, such as "1.000"."""
    return parse_number(text) if WHOLE.fullmatch(text) else None


def count_decimals(text: str) -> int:
    """Counts the digits behind the comma."""
    _, _, decimals = text.partition(",")
    return len(decimals)


def make_amount_parser(decimals: int) -> Callable[[str], Decimal | None]:
    """Makes a function that understands the amounts of a document, which all have the same number of decimals."""

    def parse(text: str) -> Decimal | None:  # noqa: WPS430 -- it needs the number of decimals
        return parse_number(text) if count_decimals(text) == decimals else None

    return parse


def parse_rate(text: str) -> Decimal | None:
    """Understands a rate such as "7,5%"."""
    match = RATE.fullmatch(text)
    return parse_number(match["number"]) if match else None


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.18"."""
    return make_date(DATE.fullmatch(text))


def parse_code(text: str) -> str | None:
    """Understands a code in one word, which can be broken over lines."""
    code = join(text)
    if ANY_DATE.fullmatch(code):
        return None
    return code if CODE.fullmatch(code) else None


def parse_document_number(text: str) -> str | None:
    """Understands the number of a document or a party: a code with a digit."""
    return parse_code(text) if re.search("[0-9]", text) else None


def parse_account(text: str) -> str | None:
    """Understands the number of a bank account."""
    account = join(text)
    return account if ACCOUNT.fullmatch(account) else None


def parse_swift(text: str) -> str | None:
    """Understands the SWIFT code of a bank."""
    return text if SWIFT.fullmatch(text) else None


def parse_iban(text: str) -> str | None:
    """Understands an IBAN. Its check digits are another matter."""
    iban = join(text)
    return iban if IBAN.fullmatch(iban) else None


def parse_currency(text: str) -> str | None:
    """Understands an ISO 4217 code."""
    return text if text in CODES else None


def parse_method(text: str) -> str | None:
    """Understands a way of payment, which has words and nothing else."""
    return text if METHOD.fullmatch(text) else None


def parse_name(text: str) -> str | None:
    """Understands a name, which has a letter."""
    return text if any(map(str.isalpha, text)) else None


def parse_words(text: str) -> str | None:
    """Understands a text without any digit, such as a label."""
    return None if re.search("[0-9]", text) else text


def join(text: str) -> str:
    """Joins a number that is broken over lines."""
    return text.replace("\n", "")


def squash(text: str) -> str:
    """Leaves out all gaps."""
    return "".join(text.split())
