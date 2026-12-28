"""Checks whether the amounts of the three tables add up."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.sums import Sums

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.invoice.shift_network.v0001.totals import Totals
    from deterministic_parser.schemas.sums import ItemAmounts


def find_mistakes(totals: Totals, items: Sequence[ItemAmounts], paid: Decimal, due: Decimal) -> Iterator[str]:
    """Describes what does not agree, given the sums of the payments and of the payments due."""
    total = totals.purchases.number
    sums = Sums(items, total, totals.currency.decimals)
    yield from sums.find_item_mistakes()
    # A discount and a tax are items, so nothing stands between the items and the total.
    if any(sums.find_mistakes({"subtotal": total})):
        yield "The items do not add up to the total."
    if paid != totals.payments.number:
        yield "The payments do not add up to their total."
    outstanding = totals.outstanding.number
    if due != outstanding:
        yield "The payments due do not add up to the outstanding balance."
    if total - totals.payments.number != outstanding:
        yield "The outstanding balance is not the total without the payments."
    due_now = totals.due_now.number
    # It is the outstanding balance or a part of it, so it lies between that and zero.
    has_same_sign = due_now * outstanding >= 0
    if not has_same_sign or abs(due_now) > abs(outstanding):
        yield "The balance due now is not a part of the outstanding balance."
