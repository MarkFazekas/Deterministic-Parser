"""Understands the dates of the layout. A date with dots starts with the day, or with a year of four digits."""

import re
from datetime import date, time
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import MONTHS

if TYPE_CHECKING:
    from collections.abc import Mapping

# spell-checker:disable -- the layout is also printed in German
GERMAN_MONTHS = (
    *("Januar", "Februar", "März", "April", "Mai", "Juni"),
    *("Juli", "August", "September", "Oktober", "November", "Dezember"),
)
GERMAN_WEEKDAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
# spell-checker:enable
MONTH_NUMBERS: Mapping[str, int] = MappingProxyType(
    {
        # In both languages.
        name: number
        for names in (MONTHS, GERMAN_MONTHS)
        for number, name in enumerate(names, start=1)
    }
)
NAME = r"[^\W\d_]+"
YEAR = "(?P<year>[0-9]{4})"
LONG_DATE = rf"(?P<day>[0-9]{{1,2}})\. (?P<month>{NAME}) {YEAR}"
PRINTED_DATES = (
    # Such as "4. March 2027", "04.03.2027" and "2027.03.04.".
    LONG_DATE,
    rf"(?P<day>[0-9]{{2}})\.(?P<month>[0-9]{{2}})\.{YEAR}",
    rf"{YEAR}\.(?P<month>[0-9]{{2}})\.(?P<day>[0-9]{{2}})\.",
)
# Such as "March 04, 2027", and in German the weekday before the long date.
UPDATE_DATE = rf"(?P<month>{NAME}) (?P<day>[0-9]{{2}}), {YEAR}"
CLOCK = r"[0-9]{2}:[0-9]{2}(?: Uhr)?$"


def parse_date(text: str) -> date | None:
    """Understands a date of the invoice or the payment."""
    for form in PRINTED_DATES:
        match = re.fullmatch(form, text)
        if match:
            return _make_date(match)
    return None


def parse_update_date(text: str) -> date | None:
    """Understands the date of the last change, whose weekday must be right."""
    match = re.fullmatch(UPDATE_DATE, text)
    if match:
        return _make_date(match)
    weekday, _, rest = text.rstrip(",").partition(", ")
    day = _make_date(re.fullmatch(LONG_DATE, rest))
    is_right = day is not None and GERMAN_WEEKDAYS[day.weekday()] == weekday
    return day if is_right and text.endswith(",") else None


def parse_time(text: str) -> time:
    """Understands the time of the last change."""
    clock, _, _ = text.partition(" ")
    return time.fromisoformat(clock)


def _make_date(match: re.Match[str] | None) -> date | None:
    if match is None:
        return None
    month = match["month"]
    # There is no month 0.
    number = MONTH_NUMBERS.get(month, 0)
    if month.isdecimal():
        number = int(month)
    year = int(match["year"])
    try:
        return date(year, number, int(match["day"]))
    except ValueError:
        return None
