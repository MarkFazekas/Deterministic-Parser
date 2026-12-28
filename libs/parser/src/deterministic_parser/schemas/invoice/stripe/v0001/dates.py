"""Understands the dates of the layout, such as `March 9, 2027`, and periods, which have a dash between two dates."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import MONTHS, make_date

if TYPE_CHECKING:
    from datetime import date

SHORT_MONTH = 3
NAMES = "|".join(MONTHS)
SHORT_NAMES = "|".join(month[:SHORT_MONTH] for month in MONTHS)
DAY = "(?P<day>[1-9][0-9]?)"
YEAR = "(?P<year>[0-9]{4})"
DATE = re.compile(f"(?P<month>{NAMES}) {DAY}, {YEAR}")
DASH = r"\s?\N{EN DASH}\s?"
HALF = "[A-Z][a-z]{2} [0-9]{1,2}"
# The first day has a year only if it differs from that of the last day.
PERIOD = re.compile(f"(?P<start>{HALF})(?P<start_year>, [0-9]{{4}})?{DASH}(?P<end>{HALF})(?P<end_year>, [0-9]{{4}})")
SHORT_DATE = re.compile(f"(?P<month>{SHORT_NAMES}) {DAY}, {YEAR}")


class Period(NamedTuple):
    """The first and the last day."""

    start: date
    end: date


def parse_date(text: str) -> date | None:
    """Understands a date with the full name of its month."""
    return make_date(DATE.fullmatch(text))


def parse_period(text: str) -> Period | None:
    """Understands two dates with short names of the months."""
    match = PERIOD.fullmatch(text)
    if match is None:
        return None
    end_year = match["end_year"]
    start_year = match["start_year"] or end_year
    start = _parse_short_date(match["start"] + start_year)
    end = _parse_short_date(match["end"] + end_year)
    if start is None or end is None or start > end:
        return None
    return Period(start, end)


def _parse_short_date(text: str) -> date | None:
    return make_date(SHORT_DATE.fullmatch(text))
