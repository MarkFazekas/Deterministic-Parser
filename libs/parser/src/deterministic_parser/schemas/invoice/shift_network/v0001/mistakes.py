"""Checks whether the amounts of the three tables add up."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.sums import ZERO, Sums, compare, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.invoice.shift_network.v0001.totals import Totals
    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch


def find_mistakes(totals: Totals, items: Sequence[ItemAmounts], paid: Decimal, due: Decimal) -> Iterator[Mismatch]:
    """Describes what does not agree, given the sums of the payments and of the payments due."""
    total = totals.purchases.number
    decimals = totals.currency.decimals
    sums = Sums(items, total, decimals)
    yield from sums.find_item_mistakes()
    # A discount and a tax are items, so nothing stands between the items and the total.
    if any(sums.find_mistakes({"subtotal": total})):
        item_sum = sum((item.printed for item in items), ZERO)
        yield describe_mismatch(("The items add up to", item_sum), ("the total is", total), decimals)
    total_paid = totals.payments.number
    outstanding = totals.outstanding.number
    balance = ("the outstanding balance is", outstanding)
    yield from compare(("The payments add up to", paid), ("their total is", total_paid), decimals)
    yield from compare(("The payments due add up to", due), balance, decimals)
    yield from compare(("The total without the payments is", total - total_paid), balance, decimals)
    due_now = totals.due_now.number
    # It is the outstanding balance or a part of it, so it lies between that and zero.
    has_same_sign = due_now * outstanding >= 0
    if not has_same_sign or abs(due_now) > abs(outstanding):
        part = ("the balance due now, which should be a part of it, is", due_now)
        yield describe_mismatch(("The outstanding balance is", outstanding), part, decimals)
