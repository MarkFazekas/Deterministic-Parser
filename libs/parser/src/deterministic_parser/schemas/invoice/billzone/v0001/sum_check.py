"""Checks whether the numbers of a document agree. A contradiction changes no value.

The amounts of the items have two decimals, and the sums as many as the total, which are often none. So the sums of a
rate differ from its items by a rounding in every correct document of that kind, and that gives no warning. If the sums
do not add up among themselves and a rounding explains it, that is one `rounding_difference` for the whole document, which
names the numbers. The samples add the rounded net amount and VAT, but the originals do not prove whether the gross
amount and the sum of the rates could come from the exact amounts, so either is a rounding. Any difference in a row, or
between the gross sum and the total, is a mistake.
"""

from collections import Counter
from functools import reduce
from operator import add
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001.parsing import ITEM_DECIMALS
from deterministic_parser.schemas.sums import (
    PERCENT,
    ROUNDING,
    ZERO,
    Mismatch,
    compare,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.invoice.billzone.v0001.parsing import Rate
    from deterministic_parser.schemas.sums import Named

NAMES = ("net", "VAT", "gross")


class Amounts(NamedTuple):
    """A net amount, its VAT and both together."""

    net: Decimal
    vat: Decimal
    gross: Decimal

    def add(self, other: Amounts) -> Amounts:
        """Adds each of the three."""
        added = map(add, self, other, strict=True)
        return Amounts(*added)


class ItemNumbers(NamedTuple):
    """The numbers of an item."""

    quantity: Decimal
    unit_price: Decimal
    rate: Rate
    amounts: Amounts

    def find_mismatches(self, number: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the item with this number."""
        net, vat, gross = self.amounts
        product = self.quantity * self.unit_price
        if not is_rounding(product, net, ITEM_DECIMALS):
            price = (f"The unit price of item {number} times its quantity is", product)
            yield describe_mismatch(price, ("its net amount is", net), ITEM_DECIMALS)
        part = self.rate.percentage * PERCENT
        # Nothing tells whether the VAT comes from the printed net amount or from the exact one.
        exact = [net * part, product * part]
        if not any(is_rounding(each, vat, ITEM_DECIMALS) for each in exact):
            tax = (f"The VAT rate of item {number} gives", exact[0])
            yield describe_mismatch(tax, ("its VAT amount is", vat), ITEM_DECIMALS)
        both = (f"The net amount and the VAT of item {number} add up to", net + vat)
        yield from compare(both, ("its gross amount is", gross), ITEM_DECIMALS)


class RateNumbers(NamedTuple):
    """The sums of a rate."""

    rate: Rate
    amounts: Amounts

    @property
    def added(self) -> Decimal:
        """The net amount and the VAT together."""
        return self.amounts.net + self.amounts.vat

    @property
    def parts(self) -> tuple[int, int, int]:
        """How many numbers of each sum are rounded. The gross sum can be that of the two rounded ones."""
        return 1, 1, 2 if self.added == self.amounts.gross else 1

    def is_of(self, item: ItemNumbers) -> bool:
        """Tells whether an item has this rate."""
        return item.rate == self.rate


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    rates: Sequence[RateNumbers]
    sums: Amounts
    total: Decimal


def find_mismatches(numbers: Numbers, decimals: int) -> list[Mismatch]:
    """Describes everything that does not agree, with a single warning for all that a rounding explains."""
    found = list(_find_all(numbers, decimals))
    rounded = [message for code, message in found if code == ROUNDING]
    mistakes = [mismatch for mismatch in found if mismatch.code != ROUNDING]
    if rounded:
        mistakes.append(Mismatch(ROUNDING, " ".join(rounded)))
    return mistakes


def are_rates_complete(numbers: Numbers) -> bool:
    """Tells whether every rate of the items has one row, and no other one is there."""
    wanted = Counter({item.rate for item in numbers.items})
    return wanted == Counter(row.rate for row in numbers.rates)


def _find_all(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    for number, item in enumerate(numbers.items, start=1):
        yield from item.find_mismatches(number)
    for row in numbers.rates:
        same = list(filter(row.is_of, numbers.items))
        yield from _check_rate(row, _add(same), decimals)
    yield from _check_sums(numbers, decimals)
    gross = ("The gross sum is", numbers.sums.gross)
    yield from compare(gross, ("the total is", numbers.total), decimals)


def _check_rate(row: RateNumbers, items: Amounts, decimals: int) -> Iterator[Mismatch]:
    """Compares the sums of a rate with its items, and its gross sum with the other two."""
    label = f"the VAT rate {row.rate.percentage}%"
    numbers = zip(NAMES, items, row.amounts, row.parts, strict=True)
    for name, first, second, rounded in numbers:
        added = (f"The {name} amounts of the items with {label} add up to", first)
        found = _compare_rounded(added, ("their sum is", second), decimals, rounded)
        # Every correct document has such a rounding.
        yield from (mismatch for mismatch in found if mismatch.code != ROUNDING)
    both = (f"The net amount and the VAT of {label} add up to", row.added)
    most = len(NAMES) if _is_rounded(items, row.amounts, decimals) else 0
    yield from _compare_rounded(both, ("the gross amount is", row.amounts.gross), decimals, most)


def _check_sums(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    """Compares the sums with those of the rates."""
    added = _add(numbers.rates)
    is_rounded = _is_rounded(_add(numbers.items), numbers.sums, decimals)
    # Each rate is rounded, and so is the sum.
    rounded = len(numbers.rates) + 1 if is_rounded else 0
    for name, first, second in zip(NAMES, added, numbers.sums, strict=True):
        rates = (f"The {name} amounts of the VAT rates add up to", first)
        yield from _compare_rounded(rates, ("their sum is", second), decimals, rounded)


def _compare_rounded(first: Named, second: Named, decimals: int, rounded: int) -> Iterator[Mismatch]:
    """Describes two numbers that differ. Sums with the decimals of the items are not rounded."""
    if first[1] != second[1]:
        yield describe_mismatch(first, second, decimals, rounded if decimals < ITEM_DECIMALS else 0)


def _is_rounded(exact: Amounts, printed: Amounts, decimals: int) -> bool:
    pairs = zip(exact, printed, strict=True)
    return all(is_rounding(first, second, decimals) for first, second in pairs)


def _add(rows: Iterable[ItemNumbers | RateNumbers]) -> Amounts:
    amounts = [row.amounts for row in rows]
    return reduce(Amounts.add, amounts, Amounts(ZERO, ZERO, ZERO))
