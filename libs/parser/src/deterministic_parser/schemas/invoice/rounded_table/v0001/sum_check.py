"""Checks whether the numbers of an invoice agree. A contradiction changes no value.

The shop rounds each amount when it prints it, so the numbers of a right invoice can differ a little. If rounding alone can
explain a difference, it is a `rounding_difference`: half a unit of the last decimal for each amount that is added up. A
larger one is a mistake, such as a lost row or a wrong digit. What a single product loses by its own rounding is no
difference at all.
"""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

ONE = Decimal(1)
MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"


class Mismatch(NamedTuple):
    """The code and the message of a warning."""

    code: str
    message: str


class _Pair(NamedTuple):
    """Two numbers that should be the same. What rounding explains is in units of the last decimal."""

    expected: Decimal
    printed: Decimal
    # What the printed number always loses, which is not reported.
    usual: Decimal
    # What the numbers can lose together.
    rounding: Decimal

    def find_code(self, decimals: int) -> str | None:
        """Tells whether and how the numbers differ."""
        gap = abs(self.printed - self.expected).scaleb(decimals)
        if gap <= self.usual:
            return None
        return ROUNDING if gap <= self.rounding else MISTAKE

    def compare(self, first: str, second: str, decimals: int) -> Iterator[Mismatch]:
        """Describes the difference if there is one. The texts say what the two numbers are."""
        code = self.find_code(decimals)
        if code is None:
            return
        expected = f"{first} {_print(self.expected, decimals)}"
        printed = f"{second} {_print(self.printed, decimals)}"
        yield Mismatch(code, f"{expected}, but {printed}.")


class ItemNumbers(NamedTuple):
    """The numbers of a row."""

    quantity: Decimal
    unit_price: Decimal
    tax: Decimal
    total: Decimal

    def is_product(self, decimals: int) -> bool:
        """Tells whether the total can be the price of all pieces with the VAT."""
        return self._pair_total(decimals).find_code(decimals) != MISTAKE

    def find_mismatches(self, number: int, rate: Decimal, decimals: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number."""
        total = self._pair_total(decimals)
        base = f"The price of item {number} times its quantity plus its VAT is"
        yield from total.compare(base, "its total is", decimals)
        # The price has lost up to half a unit, and the VAT was taken from the exact one.
        lost = HALF + HALF * rate * self.quantity
        exact = self.quantity * self.unit_price * rate
        tax = _Pair(exact, self.tax, lost, lost)
        yield from tax.compare(f"The VAT rate of the price of item {number} gives", "its VAT is", decimals)

    def _pair_total(self, decimals: int) -> _Pair:
        price = self.quantity * self.unit_price
        # The total and the VAT are both rounded. This shows only if the price of all pieces is not a whole unit.
        is_whole = count_decimals(price.normalize()) <= decimals
        usual = ZERO if is_whole else ONE
        rounding = ONE + HALF * self.quantity
        return _Pair(price + self.tax, self.total, usual, rounding)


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
        total = _Pair(self.without_tax + self.tax, self.with_tax, ZERO, ONE)
        first = "The total excluding VAT and the VAT add up to"
        yield from total.compare(first, "the total including VAT is", decimals)
        # The base is rounded too, and the VAT can be the sum of the rounded VAT of all items.
        exact = self.without_tax * self.rate
        lost = HALF + HALF * self.rate
        rounding = lost * max(count, 1)
        tax = _Pair(exact, self.tax, lost, rounding)
        yield from tax.compare("The VAT rate of the total excluding VAT gives", "the VAT is", decimals)


def find_mismatches(items: Sequence[ItemNumbers], totals: TotalNumbers, decimals: int) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for number, numbers in enumerate(items, start=1):
        yield from numbers.find_mismatches(number, totals.rate, decimals)
    _, _, taxes, sums = zip(EMPTY, *items, strict=True)
    rounding = HALF * len(items)
    total = _Pair(sum(sums, ZERO), totals.with_tax, ZERO, rounding)
    yield from total.compare("The totals of the items add up to", "the total including VAT is", decimals)
    tax = _Pair(sum(taxes, ZERO), totals.tax, ZERO, rounding)
    yield from tax.compare("The VAT of the items adds up to", "the VAT of the totals is", decimals)
    yield from totals.find_mismatches(len(items), decimals)


def take_percent(percentage: Decimal) -> Decimal:
    """Turns a percentage into a part of one."""
    return percentage * PERCENT


def _print(number: Decimal, decimals: int) -> str:
    """Prints a number with the usual number of decimals, or with more if it has them."""
    count = max(decimals, count_decimals(number.normalize()))
    return f"{number:.{count}f}"
