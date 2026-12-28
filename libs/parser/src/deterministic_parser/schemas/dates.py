"""Makes dates from their printed parts. What is no date is nothing."""

from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from re import Match

MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def make_date(match: Match[str] | None) -> date | None:
    """Makes a date from the groups `year`, `month` and `day`; the month is a number, an English name or its start."""
    if match is None:
        return None
    year, month, day = match.group("year", "month", "day")
    month_number = int(month) if month.isdecimal() else _find_month(month)
    try:
        return date(int(year), month_number, int(day))
    except ValueError:
        return None


def _find_month(name: str) -> int:
    """Returns the number of a month from its name or the start of it, or 0."""
    months = enumerate(MONTHS, start=1)
    numbers = [number for number, month in months if month.startswith(name)]
    return numbers[0] if numbers else 0
