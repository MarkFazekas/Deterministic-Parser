"""Understands the dates and the time of the layout."""

import re
from datetime import date, time

from deterministic_parser.schemas.dates import MONTHS, make_date

MONTH = "|".join(MONTHS)
# A line can end inside the date and inside the time. The page prints the whole name of the month beside the time, and
# its first three letters in the activity.
FULL_DATE = re.compile(rf"(?P<day>[0-9]{{2}})\s(?P<month>{MONTH})\s(?P<year>[0-9]{{4}})")
SHORT_DATE = re.compile("(?P<day>[0-9]{2}) (?P<month>[A-Z][a-z]{2}) (?P<year>[0-9]{4})")
TIME = re.compile(r"(?P<hour>[1-9]|1[0-2]):(?P<minute>[0-5][0-9]):(?P<second>[0-5][0-9])\s(?P<half>[AP])M")
# Such as "PST", or a name such as "Example Standard Time". A stray word is none.
ZONE = re.compile(r"[A-Z]{1,4}T|UTC|(?:[A-Z][a-z]+\s)+Time")
HALF_DAY = 12


def parse_full_date(text: str) -> date | None:
    """Understands `09 March 2027`."""
    return make_date(FULL_DATE.fullmatch(text))


def parse_short_date(text: str) -> date | None:
    """Understands `19 May 2027`, in which each month has three letters."""
    return make_date(SHORT_DATE.fullmatch(text))


def parse_time(text: str) -> time | None:
    """Understands `2:05:09 PM`."""
    match = TIME.fullmatch(text)
    if match is None:
        return None
    numbers = match.group("hour", "minute", "second")
    hour, minute, second = map(int, numbers)
    # The hour 12 is the first one of each half of the day.
    start = HALF_DAY if match["half"] == "P" else 0
    return time(start + hour % HALF_DAY, minute, second)


def parse_zone(text: str) -> str | None:
    """Accepts the name of a time zone."""
    return text if ZONE.fullmatch(text) else None
