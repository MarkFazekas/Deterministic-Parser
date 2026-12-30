"""Compares the period of an item with that of the invoice and with its quantity."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001.values import parse_date

if TYPE_CHECKING:
    from datetime import date
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims

    # The first and the last day.
    type Period = tuple[date, date]


def check_period(claims: Claims, text: Text, days: Decimal | None) -> None:
    """Warns about a period such as "05.06. - 05.19." that leaves that of the invoice, or has not as many days."""
    if claims.period is None:
        return
    start, end = text.text.split(" - ")
    first = _find_day(start, claims.period)
    last = _find_day(end, claims.period)
    if first is None or last is None or last < first:
        message = f"The period {text.text} of an item is not in that of the invoice."
        claims.document.warn("contradictory_dates", message, text)
        return
    count = (last - first).days + 1
    if days is not None and days != count:
        message = f"The period {text.text} of an item has {count} days, but its quantity is {days} days."
        claims.document.warn("contradictory_dates", message, text)


def _find_day(day: str, period: Period) -> date | None:
    """Finds the date of a day without a year. The invoice can run over the end of a year."""
    start, end = period
    for year in (start.year, end.year):
        found = parse_date(f"{year}.{day}")
        if found and start <= found <= end:
            return found
    return None
