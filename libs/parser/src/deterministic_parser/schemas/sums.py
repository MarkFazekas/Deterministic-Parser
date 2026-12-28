"""Checks whether the amounts add up. It allows the differences that the ways of rounding of the layout produce."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

ZERO = Decimal(0)
HALF = Decimal("0.5")
PERCENT = Decimal("0.01")


class ItemAmounts(NamedTuple):
    """The numbers of one item, as far as they are printed."""

    unit_cost: Decimal | None
    quantity: Decimal | None
    amount: Decimal | None

    @property
    def printed(self) -> Decimal:
        """The printed amount, which may be rounded."""
        return self.amount or ZERO

    @property
    def exact(self) -> Decimal:
        """The amount before any rounding."""
        if self.unit_cost is None or self.quantity is None:
            return self.printed
        return self.unit_cost * self.quantity

    def is_product(self, decimals: int) -> bool:
        """Tells whether all three are printed and the amount is the unit cost times the quantity."""
        is_complete = None not in {self.unit_cost, self.quantity, self.amount}
        return is_complete and _is_rounded(self.printed, self.exact, decimals)


class Sums:
    """The items and the total of an invoice, with which the other amounts have to agree."""

    def __init__(self, items: Sequence[ItemAmounts], total: Decimal, decimals: int) -> None:
        """Takes the number of decimals to which the invoice rounds."""
        self._items = items
        self._total = total
        self._decimals = decimals
        # Each line can be rounded before it is added, or only the sum of all.
        rounded_first = sum((item.printed for item in items), ZERO)
        rounded_last = sum((item.exact for item in items), ZERO)
        self._item_sums = (rounded_first, rounded_last)

    def find_item_mistakes(self) -> Iterator[str]:
        """Describes each item whose amount is not its unit cost times its quantity."""
        for number, item in enumerate(self._items, start=1):
            # An amount may also be printed with all its decimals.
            decimals = max(self._decimals, count_decimals(item.printed))
            is_right = _is_rounded(item.printed, item.exact, decimals)
            if item.amount is not None and not is_right:
                yield f"The amount of item {number} is not its unit cost times its quantity."

    def find_mistakes(self, amounts: Mapping[str, Decimal]) -> Iterator[str]:
        """Describes what does not agree in the rows between the items and the total. A missing row counts as zero."""
        subtotal = amounts.get("subtotal", ZERO)
        discount = amounts.get("discount", ZERO)
        rate = amounts.get("tax_rate", ZERO) * PERCENT
        tax = amounts.get("tax", ZERO)
        shipping = amounts.get("shipping", ZERO)
        if not self._agrees(subtotal, self._item_sums):
            yield "The items do not add up to the subtotal."
        # The tax and the total come from the rounded amounts or from the exact ones.
        taxed = [each + discount for each in (subtotal, *self._item_sums)]
        if not self._agrees(tax, (base * rate for base in taxed)):
            yield "The tax is not the tax rate of the subtotal and the discount."
        totals = [base + base * rate + shipping for base in taxed]
        printed_sum = subtotal + discount + tax + shipping
        if self._total != printed_sum and not self._agrees(self._total, totals):
            yield "The amounts do not add up to the total."

    def _agrees(self, printed: Decimal, candidates: Iterable[Decimal]) -> bool:
        return any(_is_rounded(printed, exact, self._decimals) for exact in candidates)


def count_decimals(number: Decimal) -> int:
    """Counts the digits after the decimal point."""
    # Without the format, a very small number would be written with an exponent.
    _, _, fraction = f"{number:f}".partition(".")
    return len(fraction)


def _is_rounded(printed: Decimal, exact: Decimal, decimals: int) -> bool:
    """Tells whether a number can be the rounded form of another one; a half may go up or down."""
    difference = abs(printed - exact)
    return difference.scaleb(decimals) <= HALF
