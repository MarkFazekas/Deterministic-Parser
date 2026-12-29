"""Reads dates with the name of a month in any language, such as "Tuesday, March 4, 2031".

No wording is in this library: the names come from the language data of Babel, whose version is pinned, so that nothing
depends on the languages of the machine.
"""

import re
from enum import StrEnum
from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection
    from datetime import date


class Order(StrEnum):
    """The orders in which a layout can print the day, the month and the year. The weekday may stand before or behind them."""

    DAY_MONTH_YEAR = "dMy"
    MONTH_DAY_YEAR = "Mdy"
    YEAR_MONTH_DAY = "yMd"
    YEAR_DAY_MONTH = "ydM"


ANY_ORDER = tuple(Order)
# A year, a day and a letter in any order. Most other texts lack one of them, and then nothing has to be loaded.
SOME_DATE = re.compile(r"(?=.*(?<!\d)\d{4}(?!\d))(?=.*(?<!\d)\d{1,2}(?!\d)).*[^\W\d_]")


def parse_named_date(text: str, orders: Collection[Order] = ANY_ORDER, beside: str = "") -> date | None:
    """Understands a date with a year of four digits, a day and the name of a month, with or without the weekday.

    Give the orders that the layout prints, or none if it prints the one of the reader: the parts cannot be confused.
    Everything else in the text must be what the language of the month writes between the parts. The weekday must be
    right. If the text means different dates in different languages, the answer is nothing, unless `beside`, another
    date of the same document as it is printed, fits only some of them. An abbreviated month needs a weekday or `beside`.

    Loading the languages takes about half a second or more for each document, so first try the usual language of the layout.
    """
    if SOME_DATE.match(text) is None:
        return None
    readings = import_module("deterministic_parser.schemas.date_readings")
    found: date | None = readings.find_date(text, tuple(orders), beside)
    return found
