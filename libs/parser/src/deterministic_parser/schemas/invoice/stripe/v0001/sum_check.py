"""Checks whether the amounts of a document add up."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.sums import PERCENT, ZERO, Sums, compare, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch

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

    @property
    def count(self) -> int:
        """The number of rows whose amounts are clear."""
        return sum(map(len, (self.plain, self.discounts, self.taxes)))


def is_rate_of(rate: Decimal, base: Decimal, amount: Decimal, decimals: int) -> bool:
    """Tells whether an amount is a percentage of another one, after rounding."""
    return is_rounding(base * rate * PERCENT, amount, decimals)


def find_mistakes(
    items: Sequence[ItemAmounts], amounts: Amounts, decimals: int, *, are_all_read: bool
) -> Iterator[Mismatch]:
    """Describes what does not add up. Sums are only checked if all items and rows are read."""
    subtotal = amounts.plain.get("subtotal", ZERO)
    sums = Sums(items, subtotal, decimals)
    yield from sums.find_item_mistakes()
    yield from _check_taxes(amounts, decimals)
    if are_all_read:
        yield from sums.find_mistakes({"subtotal": subtotal})
        yield from _check_totals(amounts, subtotal, decimals)


def _check_taxes(amounts: Amounts, decimals: int) -> Iterator[Mismatch]:
    for rate, base, amount in amounts.taxes:
        if not is_rate_of(rate, base, amount, decimals):
            exact = base * rate * PERCENT
            part = (f"{rate} % of {base} is", exact)
            yield describe_mismatch(part, ("the tax is", amount), decimals)


def _check_totals(amounts: Amounts, subtotal: Decimal, decimals: int) -> Iterator[Mismatch]:
    reduced = subtotal + sum(amounts.discounts, ZERO)
    tax = sum((amount for _, _, amount in amounts.taxes), ZERO)
    without_tax = amounts.plain.get("total_excluding_tax", reduced)
    # The prices may include the tax.
    if without_tax not in {reduced, reduced - tax}:
        rows = ("The subtotal and the discounts add up to", reduced)
        yield describe_mismatch(rows, ("the total without tax is", without_tax), decimals)
    total = amounts.plain["total"]
    yield from compare(("The amounts add up to", without_tax + tax), ("the total is", total), decimals)
    last = amounts.plain["last"]
    yield from compare(("The total is", total), ("the last amount is", last), decimals)
