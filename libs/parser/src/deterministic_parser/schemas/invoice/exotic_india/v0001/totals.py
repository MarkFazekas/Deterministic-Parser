"""Reads the rows below the items: an adjustment, which is optional, and the total."""

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.exotic_india.v0001.amounts import parse_money
from deterministic_parser.schemas.invoice.exotic_india.v0001.labels import ADJUSTMENT, TOTAL, claim_label
from deterministic_parser.schemas.sums import count_decimals, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.exotic_india.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.exotic_india.v0001.rows import Row, Rows

# An adjustment and the total.
MOST_ROWS = 2
ADDED = "The items and the adjustment add up to"


def find_symbol(rows: Rows) -> str:
    """Returns the printed currency of the total, or nothing if there is no clear total."""
    for row in rows.totals[-1:]:
        money = parse_money(row.amount.text)
        if money:
            return money.symbol
    return ""


def read_totals(document: Document, rows: Rows, *, is_foreign: bool) -> None:
    """Reads the rows, and warns if the amounts do not add up."""
    if not rows.totals:
        return
    last = rows.totals[-1]
    total = parse_money(last.amount.text)
    if total is None or total.is_reduction:
        return
    printed_sum = _add_up(rows)
    adds_up = printed_sum == total.amount
    if is_foreign and not (adds_up and _can_prove(rows, total)):
        return
    claim = partial(claim_label, document, is_foreign=is_foreign)
    for row, money in _find_adjustments(rows, total):
        if claim(row.last_line, ADJUSTMENT):
            _read_amount(document, "adjustment", row, money)
    if claim(last.last_line, TOTAL):
        _read_amount(document, "total", last, total)
        derive_currency(document, total.symbol, last.amount.page)
    if not adds_up:
        printed = ("the total is", total.amount)
        mismatch = describe_mismatch((ADDED, printed_sum), printed, count_decimals(total.amount))
        document.warn(*mismatch, last.amount.page)


def _add_up(rows: Rows) -> Decimal:
    others = (*rows.items, *rows.totals[:-1])
    amounts = [parse_money(row.amount.text) for row in others]
    return sum((money.amount for money in amounts if money), Decimal(0))


def _can_prove(rows: Rows, total: Money) -> bool:
    """Tells whether amounts that add up tell what the rows are, although no label is known."""
    has_items = bool(rows.items) and total.amount != 0
    return has_items and len(rows.totals) <= MOST_ROWS


def _find_adjustments(rows: Rows, total: Money) -> Iterator[tuple[Row, Money]]:
    """Finds the rows above the total with a clear reduction in the same currency."""
    for row in rows.totals[:-1]:
        money = parse_money(row.amount.text)
        if money and money.is_reduction and money.symbol == total.symbol:
            yield row, money


def _read_amount(document: Document, name: str, row: Row, money: Money) -> None:
    document.data.read(name, row.amount, convert=lambda _: money.amount)
