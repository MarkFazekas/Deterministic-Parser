"""Understands all amounts together, because the sums tell whether each one is right."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.labels import ROUNDING
from deterministic_parser.schemas.invoice.libristo.v0001.last_rows import sort_rows
from deterministic_parser.schemas.invoice.libristo.v0001.mistakes import Numbers, find_mistakes
from deterministic_parser.schemas.invoice.libristo.v0001.summary import Converted, understand_summary
from deterministic_parser.schemas.invoice.libristo.v0001.values import parse_money, parse_quantity, parse_vat_rate
from deterministic_parser.schemas.sums import ZERO

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.libristo.v0001.closing import Closing, Pair
    from deterministic_parser.schemas.invoice.libristo.v0001.find_table import Row, Rows
    from deterministic_parser.schemas.invoice.libristo.v0001.last_rows import LastRow, SortedRows
    from deterministic_parser.schemas.invoice.libristo.v0001.values import Money


class Amounts(NamedTuple):
    """What is understood of the table and the summary."""

    total: Money
    items: Sequence[Row]
    last_rows: Sequence[LastRow]
    paid: Pair | None
    due: Pair | None
    summary: Converted | None
    # Whether everything on the page is understood, and the sums prove it.
    is_proved: bool


def understand_amounts(claims: Claims, rows: Rows, closing: Closing) -> Amounts | None:
    """Understands all amounts, and warns about those that do not agree.

    A sum with an amount that is not understood says nothing.
    """
    total = parse_money(closing.total.amount.text)
    if total is None:
        return None
    parts = sort_rows(rows.rows, is_foreign=claims.is_foreign)
    amounts = Amounts(
        total=total,
        items=[row for row in parts.items if _is_understood(row, total)],
        last_rows=[last for last in parts.last_rows if _is_single(last.row, total)],
        paid=_understand_pair(closing.paid, total),
        due=_understand_pair(closing.due, total),
        summary=understand_summary(closing, total),
        is_proved=False,
    )
    if rows.has_unread_line or not _are_all(parts, amounts):
        return amounts
    mistakes = list(find_mistakes(_collect(claims, amounts)))
    if not claims.is_foreign:
        for mistake in mistakes:
            claims.document.warn(*mistake, closing.total.label.page)
    is_proved = not mistakes and _is_closing_understood(closing, amounts)
    return amounts._replace(is_proved=is_proved and bool(total.amount))


def _are_all(parts: SortedRows, amounts: Amounts) -> bool:
    are_items_read = len(parts.items) == len(amounts.items)
    are_last_rows_read = len(parts.last_rows) == len(amounts.last_rows)
    return are_items_read and are_last_rows_read and not parts.has_unread_row


def _is_closing_understood(closing: Closing, amounts: Amounts) -> bool:
    """Tells whether every part of the summary that is there is understood, and none is there alone."""
    if bool(amounts.paid) != bool(amounts.due):
        return False
    has_all_pairs = closing.paid == amounts.paid and closing.due == amounts.due
    return has_all_pairs and bool(closing.title) == bool(amounts.summary)


def _is_understood(row: Row, total: Money) -> bool:
    """Tells whether all four numbers are understood. The two amounts are the same, as in all originals.

    If they differ, the first one may be that of a single piece, which nothing on the page says.
    """
    quantity, rate, first_amount, amount = (cell.text for cell in row.cells)
    if first_amount != amount or total.parse_same(amount) is None:
        return False
    return parse_quantity(quantity) is not None and parse_vat_rate(rate) is not None


def _is_single(row: Row, total: Money) -> bool:
    """Tells whether this can be one of the last rows, which have the quantity 1."""
    return row.cells.quantity.text == "1" and _is_understood(row, total)


def _understand_pair(pair: Pair | None, total: Money) -> Pair | None:
    if pair is None or total.parse_same(pair.amount.text) is None:
        return None
    return pair


def _collect(claims: Claims, amounts: Amounts) -> Numbers:
    total = amounts.total
    rows = [*amounts.items, *(last.row for last in amounts.last_rows)]
    rounding = [last.row for last in amounts.last_rows if last.label == ROUNDING]
    return Numbers(
        quantities=[parse_quantity(row.cells.quantity.text) or ZERO for row in amounts.items],
        amounts=[_parse(total, row.cells.amount) for row in rows],
        rounding=_parse(total, rounding[0].cells.amount) if rounding else ZERO,
        symbol=total.symbol,
        total=total.amount,
        paid=_parse(total, amounts.paid.amount) if amounts.paid else None,
        due=_parse(total, amounts.due.amount) if amounts.due else None,
        summary=amounts.summary,
        goods_count=claims.goods_count,
    )


def _parse(total: Money, cell: Text) -> Decimal:
    return total.parse_same(cell.text) or ZERO
