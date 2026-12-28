"""Understands the dates of the layout, such as `Dec 5, 2026`. No other form is certain, so it is nothing."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import make_date

if TYPE_CHECKING:
    from datetime import date

DATE = "(?P<month>[A-Z][a-z]{2,8}) (?P<day>[0-9]{1,2}), (?P<year>[0-9]{4})"
DATE_AT_THE_END = rf"(?<=\s){DATE}$"


def parse_date(text: str) -> date | None:
    """Understands a date with the name of the month."""
    return make_date(re.fullmatch(DATE, text))
