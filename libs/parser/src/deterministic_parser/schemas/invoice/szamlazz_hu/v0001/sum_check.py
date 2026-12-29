"""Checks whether the numbers of a document agree. A contradiction changes no value.

The net price and the VAT of a row are rounded, and the VAT can come from a gross price, which is rounded too. So the VAT
of a correct row can be up to one unit off, which is a `rounding_difference`. All sums are those of the printed rows, so
any other difference is a mistake.
"""

from collections import Counter
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import (
    PERCENT,
    ZERO,
    compare,
    count_decimals,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import Mismatch

# The VAT and the net price, or the VAT and the gross price.
ROUNDED_AMOUNTS = 2


class ItemNumbers(NamedTuple):
    """The numbers of a row. A code has no rate."""

    quantity: Decimal
    unit_price: Decimal
    net: Decimal
    rate: Decimal | None
    code: str | None
    vat: Decimal
    gross: Decimal

    def is_certain(self, decimals: int) -> bool:
        """Tells whether the numbers prove each other, so that one that needs several lines is complete."""
        both = self.net + self.vat
        return both == self.gross and self._is_product(decimals)

    def find_mismatches(self, number: int, decimals: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number."""
        if not self._is_product(decimals):
            price = (f"The unit price of item {number} times its quantity is", self.quantity * self.unit_price)
            yield describe_mismatch(price, ("its net price is", self.net), decimals)
        part = (self.rate or ZERO) * PERCENT
        product = self.quantity * self.unit_price
        exact = [self.net * part, product * part]
        if not any(is_rounding(vat, self.vat, decimals) for vat in exact):
            vat = (f"The VAT rate of item {number} gives", exact[0])
            yield describe_mismatch(vat, ("its VAT is", self.vat), decimals, ROUNDED_AMOUNTS)
        both = (f"The net price and the VAT of item {number} add up to", self.net + self.vat)
        yield from compare(both, ("its gross price is", self.gross), decimals)

    def _is_product(self, decimals: int) -> bool:
        """Tells whether the net price is that of all pieces. The unit price is rounded too, at its last decimal."""
        shift = decimals - count_decimals(self.unit_price)
        parts = 1 + abs(self.quantity).scaleb(shift)
        return is_rounding(self.quantity * self.unit_price, self.net, decimals, parts)


class RateNumbers(NamedTuple):
    """The VAT of a rate, or of a code, which has none."""

    rate: Decimal | None
    vat: Decimal


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    net: Decimal
    vat: Decimal
    gross: Decimal
    rates: Sequence[RateNumbers]
    total: Decimal


def find_mismatches(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    items = numbers.items
    for number, item in enumerate(items, start=1):
        yield from item.find_mismatches(number, decimals)
    net = ("The net prices of the items add up to", _add(row.net for row in items))
    yield from compare(net, ("their sum is", numbers.net), decimals)
    vat = ("The VAT of the items adds up to", _add(row.vat for row in items))
    yield from compare(vat, ("its sum is", numbers.vat), decimals)
    gross = ("The gross prices of the items add up to", _add(row.gross for row in items))
    yield from compare(gross, ("their sum is", numbers.gross), decimals)
    yield from compare(("The sum of the gross prices is", numbers.gross), ("the total is", numbers.total), decimals)
    yield from _check_rates(numbers, decimals)


def are_rates_complete(numbers: Numbers) -> bool:
    """Tells whether every rate and every code of the items has one line, and no other one is there."""
    items = {(item.rate, item.code) for item in numbers.items}
    wanted = Counter(rate for rate, _ in items)
    return wanted == Counter(line.rate for line in numbers.rates)


def _add(amounts: Iterable[Decimal]) -> Decimal:
    return sum(amounts, ZERO)


def _check_rates(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    for rate in dict.fromkeys(line.rate for line in numbers.rates):
        items = [item.vat for item in numbers.items if item.rate == rate]
        printed = [line.vat for line in numbers.rates if line.rate == rate]
        name = "the codes" if rate is None else f"the rate {rate} %"
        added = (f"The VAT of the items with {name} adds up to", _add(items))
        yield from compare(added, ("its sum is", _add(printed)), decimals)
