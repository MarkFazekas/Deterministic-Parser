"""Checks whether the numbers of an invoice agree. A contradiction changes no value.

There is no tolerance for what is only added, because each printed amount is already rounded: a difference of a single
cent is reported, also where the shop itself made it. A product is allowed the half of the last decimal by which it is
rounded. The VAT is also allowed what its base may have lost by rounding: less than one cent for a rate below 100%, but
in a row that times the quantity. A wrong digit in the VAT of a row still shows in the total of the row and in the sum.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal


class ItemNumbers(NamedTuple):
    """The numbers of a row."""

    quantity: Decimal
    unit_price: Decimal
    tax: Decimal
    total: Decimal

    def is_total_right(self, decimals: int) -> bool:
        """Tells whether the total is the price of all pieces with the VAT."""
        price = self.quantity * self.unit_price
        return _is_near(self.total, price + self.tax, HALF, decimals)

    def is_tax_right(self, rate: Decimal, decimals: int) -> bool:
        """Tells whether the VAT fits the rate. The price can be rounded too."""
        exact = self.quantity * self.unit_price * rate
        lost = HALF * rate * self.quantity
        return _is_near(self.tax, exact, HALF + lost, decimals)


# So that the sums of an invoice without items are zero.
EMPTY = ItemNumbers(ZERO, ZERO, ZERO, ZERO)


class TotalNumbers(NamedTuple):
    """The numbers of the totals."""

    without_tax: Decimal
    # As a part of one.
    rate: Decimal
    tax: Decimal
    with_tax: Decimal

    def is_tax_right(self, decimals: int) -> bool:
        """Tells whether the VAT fits the rate."""
        exact = self.without_tax * self.rate
        lost = HALF * self.rate
        return _is_near(self.tax, exact, HALF + lost, decimals)


def find_mistakes(items: Sequence[ItemNumbers], totals: TotalNumbers, decimals: int) -> Iterator[str]:
    """Describes everything that does not agree."""
    for number, numbers in enumerate(items, start=1):
        if not numbers.is_total_right(decimals):
            yield f"The total of item {number} is not its price times its quantity plus its VAT."
        if not numbers.is_tax_right(totals.rate, decimals):
            yield f"The VAT of item {number} is not the VAT rate of its price."
    _, _, taxes, sums = zip(EMPTY, *items, strict=True)
    if sum(sums) != totals.with_tax:
        yield "The totals of the items do not add up to the total including VAT."
    if sum(taxes) != totals.tax:
        yield "The VAT of the items does not add up to the VAT of the totals."
    if totals.without_tax + totals.tax != totals.with_tax:
        yield "The total excluding VAT and the VAT do not add up to the total including VAT."
    if not totals.is_tax_right(decimals):
        yield "The VAT is not the VAT rate of the total excluding VAT."


def take_percent(percentage: Decimal) -> Decimal:
    """Turns a percentage into a part of one."""
    return percentage * PERCENT


def _is_near(printed: Decimal, exact: Decimal, tolerance: Decimal, decimals: int) -> bool:
    """Compares two numbers. The tolerance is in units of the last decimal."""
    difference = abs(printed - exact)
    return difference.scaleb(decimals) <= tolerance
