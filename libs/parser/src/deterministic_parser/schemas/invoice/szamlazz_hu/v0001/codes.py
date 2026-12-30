"""Knows the forms of the numbers and codes of the layout, so that no other text is taken for one."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.iban import is_valid_iban

if TYPE_CHECKING:
    from datetime import date

DATE = re.compile(r"(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})[.]")
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"
# It has a digit and no space.
CODE = r"(?=.*[0-9])[^\W_]+(?:[-/][^\W_]+)*"
# That of a company, that of a private person, or a VAT ID.
TAX_NUMBER = "(?:[A-Z]{2} ?)?[0-9][0-9A-Z]{5,}(?:-[0-9]{1,2})*"
TAX_NUMBERS = f"{TAX_NUMBER}(?:, {TAX_NUMBER})?"
# Only a tax number looks like the first one, whatever its label says.
CERTAIN_TAX_NUMBER = "(?:[0-9]{8}-[0-9]-[0-9]{2}|[A-Z]{2} ?[0-9]{8}).*"
# At least seven digits, in groups or in one piece, and no tax number. A single digit at the end belongs to no group.
PHONE = r"(?![0-9]{8}-[0-9]-[0-9]{2}$)(?=(?:\D*[0-9]){7})(?:[+0-9()/-]{8,}|[+0-9()/-]+(?: [0-9()/-]+)* [0-9()/-]{2,})"
# Groups of eight digits, a number without groups, an IBAN with or without groups of four, or the start of an IBAN with
# the groups of eight behind it. A single hyphen stands for none.
DOMESTIC = "[0-9]{8}(?:-[0-9]{8}){1,2}"
IBAN = r"[A-Z]{2}[0-9]{2}(?:\s?[0-9A-Z]{4})+"
ACCOUNT = rf"(?:IBAN:?\s)?(?:{DOMESTIC}|[0-9]{{16}}|[0-9]{{24}}|{IBAN}|[A-Z]{{2}}[0-9]{{2}}\s?{DOMESTIC})|-"
# The usual forms. A private person has ten digits, and a company a number, a VAT ID or both. A phone has its country.
USUAL_TAX_NUMBER = "[0-9]{10}|[0-9]{8}-[0-9]-[0-9]{2}(?:, [A-Z]{2} ?[0-9]{8})?|[A-Z]{2} ?[0-9]{8}"
USUAL_PHONE = r"(?:\D*[0-9]){9,12}\D*"
# "D-ACME-17" is the number of a proforma. That of any other document has a year: "ACME-2031-17" or "E-ACME-2031-17".
PROFORMA_NUMBER = "(?!.*-20[0-9]{2}-)[A-Z]-[A-Z0-9]+-[0-9]+"
YEAR_NUMBER = "(?:.*-)?20[0-9]{2}-[0-9]+"


def parse_code(text: str) -> str | None:
    """Understands a number of a document or an order. It is never a date."""
    is_date = re.fullmatch(ANY_DATE, text)
    return text if re.fullmatch(CODE, text) and not is_date else None


def parse_date(text: str) -> date | None:
    """Understands a date such as `2031.06.03.`."""
    return make_date(DATE.fullmatch(text))


def is_usual_account(text: str) -> bool:
    """Tells whether nothing shows that a digit is missing or too many. An IBAN has check digits."""
    number = re.sub(r"IBAN:?\s|\s", "", text)
    is_domestic = number[:1] in "-0123456789"
    return is_domestic or is_valid_iban(number.replace("-", ""))
