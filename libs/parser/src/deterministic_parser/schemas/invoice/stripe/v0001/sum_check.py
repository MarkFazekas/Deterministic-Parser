"""Checks whether the amounts of a document add up."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, Sums

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import ItemAmounts

    # The rate, the base and the amount.
    TaxAmounts = tuple[Decimal, Decimal, Decimal]


class Amounts:
    """The amounts of the totals, as far as they are clear."""

    def __init__(self) -> None:
        """Starts without any."""
        # By the names of the rows that have only a label.
        self.plain: dict[str, Decimal] = {}
        self.discounts: list[Decimal] = []
        self.taxes: list[TaxAmounts] = []


def is_rate_of(rate: Decimal, base: Decimal, amount: Decimal, decimals: int) -> bool:
    """Tells whether an amount is a percentage of another one, after rounding."""
    difference = abs(amount - base * rate * PERCENT)
    return difference.scaleb(decimals) <= HALF


def find_mistakes(items: Sequence[ItemAmounts], amounts: Amounts, decimals: int) -> Iterator[str]:
    """Describes what does not add up."""
    subtotal = amounts.plain.get("subtotal", ZERO)
    total = amounts.plain.get("total", ZERO)
    sums = Sums(items, subtotal, decimals)
    yield from sums.find_item_mistakes()
    yield from sums.find_mistakes({"subtotal": subtotal})
    if not all(is_rate_of(*tax, decimals) for tax in amounts.taxes):
        yield "A tax is not its rate of the amount in its label."
    reduced = subtotal + sum(amounts.discounts, ZERO)
    tax = sum((amount for _, _, amount in amounts.taxes), ZERO)
    without_tax = amounts.plain.get("total_excluding_tax", reduced)
    # The prices may include the tax.
    if without_tax not in {reduced, reduced - tax}:
        yield "The subtotal and the discounts do not add up to the total without tax."
    if total != without_tax + tax:
        yield "The amounts do not add up to the total."
    if amounts.plain.get("last") != total:
        yield "The last amount is not the total."
