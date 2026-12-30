"""Decides what of the table and the summary can be read, by their numbers."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.netfone.v0001.arithmetic import (
    add,
    understand_item,
    understand_summary,
    understand_sums,
)
from deterministic_parser.schemas.invoice.netfone.v0001.mistakes import (
    Numbers,
    Subtotal,
    find_doubtful_durations,
    find_mistakes,
)
from deterministic_parser.schemas.invoice.netfone.v0001.notes import read_notes
from deterministic_parser.schemas.invoice.netfone.v0001.table import TableReader
from deterministic_parser.schemas.invoice.netfone.v0001.totals import read_summary

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schemas.invoice.netfone.v0001.arithmetic import ItemNumbers
    from deterministic_parser.schemas.invoice.netfone.v0001.body import Body
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.netfone.v0001.sections import PlacedItem, Section


def read_body(claims: Claims, body: Body) -> None:
    """Reads the table, the summary and the notes.

    In an unknown language, only the amounts prove what the columns and the rows are. So nothing is read unless all of
    them agree.
    """
    items = [understand_item(item.row) for item in body.table.items]
    numbers = _understand_all(body, items)
    if claims.is_foreign and not (numbers and numbers.is_proof):
        return
    if numbers:
        _warn_about_mistakes(claims, numbers, body)
    TableReader(claims).read(body.headers, body.table, items)
    _read_summary(claims, body)
    read_notes(claims, body.notes)


def _read_summary(claims: Claims, body: Body) -> None:
    """Reads the currency and the summary, whose tax bases have it too."""
    symbol = body.headers.symbol
    if not symbol:
        return
    for printed in body.headers.symbols:
        claims.document.fixed_text(printed, printed.text)
    derive_currency(claims.document, symbol, body.headers.symbols[0].page)
    if body.summary:
        read_summary(claims, body.summary, symbol)


def _understand_all(body: Body, items: Sequence[ItemNumbers | None]) -> Numbers | None:
    """Puts all numbers together, or nothing if one is missing, because then no sum says anything."""
    table, symbol = body.table, body.headers.symbol
    known = [item for item in items if item]
    if not table.is_whole or len(known) < len(items):
        return None
    rows = list(zip(table.items, known, strict=True))
    sections = (*table.contracts, *table.phones)
    subtotals = [subtotal for section in sections if (subtotal := _understand_section(section, rows))]
    totals = understand_summary(body.summary, symbol) if body.summary and symbol else None
    are_known = len(subtotals) == len(sections)
    return Numbers(known, subtotals, totals) if are_known else None


def _understand_section(section: Section, rows: Sequence[tuple[PlacedItem, ItemNumbers]]) -> Subtotal | None:
    printed = understand_sums(section.subtotal.amounts) if section.subtotal else None
    if printed is None:
        return None
    own = [numbers.sums for item, numbers in rows if item.is_in(section)]
    return Subtotal(section.heading.number.text, add(own), printed)


def _warn_about_mistakes(claims: Claims, numbers: Numbers, body: Body) -> None:
    page = body.summary.payable.label.page if body.summary else None
    for mistake in find_mistakes(numbers):
        claims.document.warn(*mistake, page)
    for place in find_doubtful_durations(numbers.items):
        printed = numbers.items[place].quantity.number
        message = (
            f'The duration "{printed.text}" times the unit price is far from the net amount of item {place + 1}. The '
            "amount follows the exact time of the calls, but that explains only a small difference, so nothing proves "
            "the duration and the unit price."
        )
        claims.document.warn("duration_doubtful", message, printed)
