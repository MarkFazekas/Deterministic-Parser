"""Understands the dates of the layout, such as `Mar 9, 2027`."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import make_date

if TYPE_CHECKING:
    from datetime import date

DATE = re.compile("(?P<month>[A-Z][a-z]{2}) (?P<day>[0-9]{1,2}), (?P<year>[0-9]{4})")


def parse_date(text: str) -> date | None:
    """Understands a date with the short English name of a month."""
    return make_date(DATE.fullmatch(text))
