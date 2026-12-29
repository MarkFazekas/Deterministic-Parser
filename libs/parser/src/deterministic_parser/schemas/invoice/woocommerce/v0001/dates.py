"""Understands the dates of the layout, such as `March 9, 2027`, whose month can be in another language than the labels."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import MONTHS, make_date
from deterministic_parser.schemas.named_dates import Order, parse_named_date

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date

NAMES = "|".join(MONTHS)
DAY_AND_YEAR = "(?P<day>[1-9]|[12][0-9]|3[01]), (?P<year>[0-9]{4})"
DATE = re.compile(f"(?P<month>{NAMES}) {DAY_AND_YEAR}")
ENGLISH_MONTH = re.compile(rf"(?i:{NAMES})\b")
FOREIGN_DATE = re.compile(rf"\D+ {DAY_AND_YEAR}")


def parse_date(text: str, others: Sequence[str] = ()) -> date | None:
    """Understands a date with the full name of a month. The other dates of the document can tell the language."""
    usual = make_date(DATE.fullmatch(text))
    if usual or FOREIGN_DATE.fullmatch(text) is None:
        return usual
    beside = next((other for other in others if other != text), "")
    return parse_named_date(text, (Order.MONTH_DAY_YEAR,), beside)


def is_foreign_date(text: str, others: Sequence[str] = ()) -> bool:
    """Tells whether a date has a month that is not written like that in English."""
    if ENGLISH_MONTH.match(text):
        return False
    return parse_date(text, others) is not None
