"""Understands the dates of the layout. What it does not understand for certain is nothing."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.dates import make_date

if TYPE_CHECKING:
    from datetime import date

# The day always comes first when the parts are separated by slashes.
SLASH_DATE = re.compile("(?P<day>[0-9]{1,2})/(?P<month>[0-9]{1,2})/(?P<year>[0-9]{4})")
ISO_DATE = re.compile("(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})")
NAMED_DATE = re.compile("(?P<day>[0-9]{1,2}) (?P<month>[A-Z][a-z]{2,8}) (?P<year>[0-9]{4})")


def parse_date(text: str) -> date | None:
    """Understands the three formats of the layout: 27/12/2026, 2026-12-27 and 27 Dec 2026."""
    matches = (form.fullmatch(text) for form in (SLASH_DATE, ISO_DATE, NAMED_DATE))
    return make_date(next(filter(None, matches), None))
