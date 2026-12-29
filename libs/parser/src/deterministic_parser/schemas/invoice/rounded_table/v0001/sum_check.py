"""Checks whether the numbers of an invoice agree. A contradiction changes no value.

The shop rounds each amount when it prints it, so the numbers of a right invoice can differ a little. If rounding alone can
explain a difference, it is a `rounding_difference`: half a unit of the last decimal for each amount that is added up. A
larger one is a mistake, such as a lost row or a wrong digit. What a single product loses by its own rounding is no
difference at all.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import PERCENT, ZERO, count_decimals, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import Count, Mismatch


class _Pair(NamedTuple):
    """Two numbers that should be the same, and how many rounded amounts are in them."""

    expected: Decimal
    printed: Decimal
    # Those that are always there. What they lose is not reported.
    usual: Count
    # All that there can be.
    rounded: Count

    def compare(self, first: str, second: str, decimals: int) -> Iterator[Mismatch]:
        """Describes the difference if there is one. The texts say what the two numbers are."""
        if not self._is_rounding(decimals, self.usual):
            printed = (second, self.printed)
            yield describe_mismatch((first, self.expected), printed, decimals, self.rounded)

    def is_explained(self, decimals: int) -> bool:
        """Tells whether rounding alone can explain the difference."""
        return self._is_rounding(decimals, self.rounded)

    def _is_rounding(self, decimals: int, rounded: Count) -> bool:
        return is_rounding(self.expected, self.printed, decimals, rounded)


class ItemNumbers(NamedTuple):
    """The numbers of a row."""

    quantity: Decimal
    unit_price: Decimal
    tax: Decimal
    total: Decimal

    def is_product(self, decimals: int) -> bool:
        """Tells whether the total can be the price of all pieces with the VAT."""
        return self._pair_total(decimals).is_explained(decimals)

    def find_mismatches(self, number: int, rate: Decimal, decimals: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number."""
        base = f"The price of item {number} times its quantity plus its VAT is"
        yield from self._pair_total(decimals).compare(base, "its total is", decimals)
        # The price has lost up to half a unit, and the VAT was taken from the exact one.
        lost = 1 + rate * self.quantity
        exact = self.quantity * self.unit_price * rate
        tax = _Pair(exact, self.tax, lost, lost)
        first = f"The VAT rate of the price of item {number} gives"
        yield from tax.compare(first, "its VAT is", decimals)

    def _pair_total(self, decimals: int) -> _Pair:
        price = self.quantity * self.unit_price
        # The total and the VAT are both rounded. This shows only if the price of all pieces is not a whole unit.
        is_whole = count_decimals(price.normalize()) <= decimals
        both = 2
        usual = 0 if is_whole else both
        rounded = both + self.quantity
        return _Pair(price + self.tax, self.total, usual, rounded)


# So that the sums of an invoice without items are zero.
EMPTY = ItemNumbers(ZERO, ZERO, ZERO, ZERO)


class TotalNumbers(NamedTuple):
    """The numbers of the totals."""

    without_tax: Decimal
    # As a part of one.
    rate: Decimal
    tax: Decimal
    with_tax: Decimal

    def find_mismatches(self, count: int, decimals: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the totals of an invoice with this number of items."""
        rows = _Pair(self.without_tax + self.tax, self.with_tax, 0, 2)
        first = "The total excluding VAT and the VAT add up to"
        yield from rows.compare(first, "the total including VAT is", decimals)
        # The base is rounded too, and the VAT can be the sum of the rounded VAT of all items.
        exact = self.without_tax * self.rate
        lost = 1 + self.rate
        rounded = lost * max(count, 1)
        tax = _Pair(exact, self.tax, lost, rounded)
        yield from tax.compare("The VAT rate of the total excluding VAT gives", "the VAT is", decimals)


def find_mismatches(items: Sequence[ItemNumbers], totals: TotalNumbers, decimals: int) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for number, numbers in enumerate(items, start=1):
        yield from numbers.find_mismatches(number, totals.rate, decimals)
    _, _, taxes, sums = zip(EMPTY, *items, strict=True)
    count = len(items)
    total = _Pair(sum(sums, ZERO), totals.with_tax, 0, count)
    yield from total.compare("The totals of the items add up to", "the total including VAT is", decimals)
    tax = _Pair(sum(taxes, ZERO), totals.tax, 0, count)
    yield from tax.compare("The VAT of the items adds up to", "the VAT of the totals is", decimals)
    yield from totals.find_mismatches(count, decimals)


def take_percent(percentage: Decimal) -> Decimal:
    """Turns a percentage into a part of one."""
    return percentage * PERCENT
