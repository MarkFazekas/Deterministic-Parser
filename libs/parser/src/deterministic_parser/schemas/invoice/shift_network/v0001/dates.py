"""Understands the dates of the layout. What it does not understand for certain is nothing."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import MONTHS, make_date

if TYPE_CHECKING:
    from datetime import date

YEAR = "(?P<year>[0-9]{4})"
NAMED_DATE = re.compile(f"(?P<month>{'|'.join(MONTHS)}) (?P<day>[1-9][0-9]?), {YEAR}")
# The month always comes first. The header fills up both numbers with a zero, and the tables do not.
FULL_DATE = re.compile(f"(?P<month>[0-9]{{2}})/(?P<day>[0-9]{{2}})/{YEAR}")
SHORT_DATE = re.compile(f"(?P<month>[1-9][0-9]?)/(?P<day>[1-9][0-9]?)/{YEAR}")
# What a number may look like although it is a date, in any order of its parts.
SOME_DATE = re.compile(
    r"[0-9]{1,2}([-./])\s?[0-9]{1,2}\1\s?(?:[0-9]{2}){1,2}|[0-9]{4}([-./])\s?[0-9]{1,2}\2\s?[0-9]{1,2}"
)


def is_like_date(text: str) -> bool:
    """Tells whether a text looks like a date, also in a form that the layout does not use."""
    return SOME_DATE.fullmatch(text) is not None


def parse_named_date(text: str) -> date | None:
    """Understands a date such as `April 2, 2027`."""
    return make_date(NAMED_DATE.fullmatch(text))


def parse_full_date(text: str) -> date | None:
    """Understands a date such as `05/04/2027`, which is the fourth of May."""
    return make_date(FULL_DATE.fullmatch(text))


def parse_short_date(text: str) -> date | None:
    """Understands a date such as `5/4/2027`, which is the fourth of May."""
    return make_date(SHORT_DATE.fullmatch(text))
