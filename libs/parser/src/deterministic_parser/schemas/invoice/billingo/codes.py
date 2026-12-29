"""Knows the forms of the numbers and codes of all designs, so that no other text is taken for one."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.free_text import COLON

if TYPE_CHECKING:
    from datetime import date

DATE = re.compile(r"(?P<year>[0-9]{4})[.] (?P<month>[0-9]{2})[.] (?P<day>[0-9]{2})[.]")
ANY_DATE = r"[0-9]{1,4}([./-]) ?[0-9]{1,2}\1 ?[0-9]{1,4}[.]?"
# It has a digit, no space and no small letter, so that a word which touches it is no part of it.
CODE = "(?=.*[0-9])[0-9A-Z]+(?:[-/][0-9A-Z]+)*"
# Only the tax number of a company looks like this, whatever its label says.
TAX_NUMBER = "[0-9]{8}-[0-9]-[0-9]{2}"
# Groups of eight digits, or a number without groups.
ACCOUNT = "[0-9]{8}(?:[ -][0-9]{8}){1,2}|[0-9]{16,}"
SWIFT = "[0-9A-Z]{8,}"
WORD = r"[^\W\d_]{2}"
LONE_NUMBER = r"(?<!\S)[0-9]+(?!\S)"


def fits(pattern: str, text: str) -> bool:
    """Tells whether a whole text has a form."""
    return re.fullmatch(f"(?s:{pattern})", text) is not None


def is_code(form: str, text: str) -> bool:
    """Tells whether a text is a number or a code of a form. It is never a date."""
    return fits(form, text) and not fits(ANY_DATE, text)


def is_words(text: str) -> bool:
    """Tells whether a text is words without a date, a number or a second label with its value. "N26" is a word."""
    has_other = fits(rf".*(?:{COLON}|{ANY_DATE}|{LONE_NUMBER}).*", text)
    return fits(f".*{WORD}.*", text) and not has_other


def parse_date(text: str) -> date | None:
    """Understands a date such as `2031. 06. 03.`."""
    return make_date(DATE.fullmatch(text))
