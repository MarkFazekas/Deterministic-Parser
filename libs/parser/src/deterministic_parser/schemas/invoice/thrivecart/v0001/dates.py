"""Understands the dates of the layout, such as `March 9th 2027`."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import MONTHS, make_date

if TYPE_CHECKING:
    from datetime import date

NAMES = "|".join(MONTHS)
# The ending has to fit the day.
DAY = "(?P<day>1(?=st)|21(?=st)|31(?=st)|2(?=nd)|22(?=nd)|3(?=rd)|23(?=rd)|(?:[4-9]|1[0-9]|2[04-9]|30)(?=th))"
DATE = re.compile(f"(?P<month>{NAMES}) {DAY}[a-z]{{2}} (?P<year>[0-9]{{4}})")


def parse_date(text: str) -> date | None:
    """Understands a date with the full English name of a month."""
    return make_date(DATE.fullmatch(text))
