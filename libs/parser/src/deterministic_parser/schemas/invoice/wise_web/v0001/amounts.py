"""Understands the numbers, amounts and dates of the layout. What it does not understand for certain is nothing."""

import re
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from deterministic_parser.schema import Fields, Text

NUMBER = "-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:[.][0-9]+)?"
SYMBOL = r"F\s?CFA|[^0-9\s%-]+"
MONEY = re.compile(rf"(?P<before>{SYMBOL})?\s?(?P<number>{NUMBER})\s?(?P<after>{SYMBOL})?")
PERCENTAGE = re.compile(rf"(?P<number>{NUMBER})\s?%")
# The day always comes first when the parts are separated by slashes.
SLASH_DATE = re.compile("(?P<day>[0-9]{1,2})/(?P<month>[0-9]{1,2})/(?P<year>[0-9]{4})")
ISO_DATE = re.compile("(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})")
NAMED_DATE = re.compile("(?P<day>[0-9]{1,2}) (?P<month>[A-Z][a-z]{2,8}) (?P<year>[0-9]{4})")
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


class Money(NamedTuple):
    """An amount with its currency as it is printed."""

    amount: Decimal
    symbol: str


def parse_number(text: str) -> Decimal | None:
    """Understands a number such as `1,249.99`."""
    return _to_decimal(text) if re.fullmatch(NUMBER, text) else None


def parse_money(text: str) -> Money | None:
    """Understands an amount with its currency before or after it, such as `US$ -40.50` or `7.792 KWD`."""
    match = MONEY.fullmatch(text)
    if match is None:
        return None
    symbols = list(filter(None, match.group("before", "after")))
    if len(symbols) != 1:
        return None
    return Money(_to_decimal(match["number"]), symbols[0])


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `8.25 %`."""
    match = PERCENTAGE.fullmatch(text)
    return _to_decimal(match["number"]) if match else None


def parse_date(text: str) -> date | None:
    """Understands the three formats of the layout: 27/12/2026, 2026-12-27 and 27 Dec 2026."""
    matches = (form.fullmatch(text) for form in (SLASH_DATE, ISO_DATE, NAMED_DATE))
    match = next(filter(None, matches), None)
    if match is None:
        return None
    month = match["month"]
    month_number = int(month) if month.isdecimal() else _find_month(month)
    year = int(match["year"])
    try:
        return date(year, month_number, int(match["day"]))
    except ValueError:
        return None


def read_if_clear[Parsed: (Decimal, date)](
    fields: Fields,
    name: str,
    text: Text | None,
    parse: Callable[[str], Parsed | None],
) -> Parsed | None:
    """Reads a text as data only if it can be understood; otherwise it stays a leftover."""
    parsed = parse(text.text) if text else None
    if parsed is not None:
        fields.read(name, text, convert=lambda _: parsed)
    return parsed


def _to_decimal(number: str) -> Decimal:
    return Decimal(number.replace(",", ""))


def _find_month(name: str) -> int:
    """Returns the number of a month from its name or the start of it, or 0."""
    months = enumerate(MONTHS, start=1)
    numbers = [number for number, month in months if month.startswith(name)]
    return numbers[0] if numbers else 0
