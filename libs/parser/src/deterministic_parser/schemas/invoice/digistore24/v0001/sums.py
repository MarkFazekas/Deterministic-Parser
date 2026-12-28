"""Checks whether the amounts add up. It allows the differences that the ways of rounding of the layout produce."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.digistore24.v0001.amounts import HALF, count_decimals, is_rounded

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

ZERO = Decimal(0)
PERCENT = Decimal("0.01")


class ItemAmounts(NamedTuple):
    """The numbers of one item."""

    unit_price: Decimal
    quantity: Decimal
    total: Decimal

    @property
    def exact(self) -> Decimal:
        """The amount before any rounding."""
        return self.unit_price * self.quantity


class Totals(NamedTuple):
    """The amounts below the items."""

    net: Decimal
    tax_rate: Decimal
    tax: Decimal
    total: Decimal


class Discount(NamedTuple):
    """The discount, and its rate in percent if that is printed."""

    amount: Decimal = ZERO
    rate: Decimal | None = None


class Sums:
    """The items and the discount, with which the totals have to agree."""

    def __init__(self, items: Sequence[ItemAmounts], discount: Discount, decimals: int) -> None:
        """Takes the number of decimals to which the invoice rounds."""
        self._items = items
        self._discount = discount
        self._decimals = decimals
        # Each line can be rounded before it is added, or only the sum of all.
        rounded_first = sum((item.total for item in items), ZERO)
        rounded_last = sum((item.exact for item in items), ZERO)
        self._sums = (rounded_first, rounded_last)

    def find_mistakes(self, totals: Totals) -> Iterator[str]:
        """Describes what does not agree."""
        for number, item in enumerate(self._items, start=1):
            if not self._agrees(item.total, [item.exact]):
                yield f"The amount of item {number} is not its unit price times its quantity."
        if not self._has_rate():
            yield "The discount is not its rate of the items."
        nets = [each + self._discount.amount for each in self._sums]
        if not self._agrees(totals.net, nets):
            yield "The items and the discount do not add up to the net sum."
        rate = totals.tax_rate * PERCENT
        taxes = [net * rate for net in (totals.net, *nets)]
        if not self._agrees(totals.tax, taxes):
            yield "The tax is not the tax rate of the net sum."
        exact_totals = [net * (1 + rate) for net in nets]
        printed_total = totals.net + totals.tax
        if not self._agrees(totals.total, (printed_total, *exact_totals)):
            yield "The net sum and the tax do not add up to the total."

    def _agrees(self, printed: Decimal, candidates: Iterable[Decimal]) -> bool:
        return any(is_rounded(printed, exact, self._decimals) for exact in candidates)

    def _has_rate(self) -> bool:
        """Tells whether the discount fits its rate, which may be rounded itself."""
        amount, rate = self._discount
        if rate is None:
            return True
        half_step = HALF.scaleb(-count_decimals(rate))
        smallest = HALF.scaleb(-self._decimals)
        for each in self._sums:
            difference = abs(amount - each * rate * PERCENT)
            if difference <= smallest + abs(each) * half_step * PERCENT:
                return True
        return False
