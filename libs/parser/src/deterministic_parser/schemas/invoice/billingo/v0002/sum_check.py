"""Checks whether the numbers of a document agree. A contradiction changes no value.

The seller chooses whether the amounts of the rows are rounded to whole forints or to two decimals, and the document does
not say which. If no row has decimals, they are whole. Each total is rounded on its own, so the totals of a correct
document can miss each other by one, which is a `rounding_difference`. A total that is not the sum of its rows is a
mistake.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.v0002.amounts import ROW_DECIMALS
from deterministic_parser.schemas.sums import (
    PERCENT,
    ZERO,
    count_decimals,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import Mismatch

    type Key = tuple[Decimal | None, str | None]


class ItemNumbers(NamedTuple):
    """The numbers of a row. A code has no rate."""

    quantity: Decimal
    unit_price: Decimal
    net: Decimal
    rate: Decimal | None
    code: str | None
    gross: Decimal

    @property
    def key(self) -> Key:
        """The rate or the code."""
        return self.rate, self.code

    @property
    def product(self) -> Decimal:
        """The net price before it is rounded."""
        return self.quantity * self.unit_price

    @property
    def exact_vats(self) -> tuple[Decimal, Decimal]:
        """The VAT before it is rounded, of the printed net price and of the exact one. Either can be the right one."""
        factor = (self.rate or ZERO) * PERCENT
        return self.net * factor, self.product * factor

    def find_mismatches(self, number: int, decimals: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number, whose amounts are rounded to some decimals."""
        product = self.product
        # The unit price is printed with all its decimals, so only the net price is rounded, whatever the quantity is.
        if not is_rounding(product, self.net, decimals):
            price = (f"The unit price of item {number} times its quantity is", product)
            yield describe_mismatch(price, ("its net price is", self.net), decimals)
        first, second = self.exact_vats
        net = self.net
        exact = (net + first, net + second, product + second)
        if not _agrees(self.gross, exact, decimals):
            both = (f"The net price and the VAT of item {number} are", exact[0])
            yield describe_mismatch(both, ("its gross price is", self.gross), decimals)


class RateNumbers(NamedTuple):
    """The VAT of a rate or of a code."""

    rate: Decimal | None
    code: str | None
    vat: Decimal

    @property
    def key(self) -> Key:
        """The rate or the code."""
        return self.rate, self.code


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    net: Decimal
    rates: Sequence[RateNumbers]
    total: Decimal

    @property
    def has_all_rates(self) -> bool:
        """Tells whether every rate and every code of the items has one line, and no other one is there."""
        wanted = {row.key for row in self.items}
        found = {line.key for line in self.rates}
        return found == wanted and len(self.rates) == len(wanted)

    def count_row_decimals(self, decimals: int) -> int:
        """Tells to how many decimals the rows are rounded, if the totals have some. A zero at the end is not printed."""
        amounts = [amount for row in self.items for amount in (row.net, row.gross)]
        are_whole = decimals == 0 and not any(map(count_decimals, amounts))
        return 0 if are_whole else ROW_DECIMALS


def find_mismatches(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    rows = numbers.count_row_decimals(decimals)
    for number, item in enumerate(numbers.items, start=1):
        yield from item.find_mismatches(number, rows)
    net = _add(row.net for row in numbers.items)
    if not is_rounding(net, numbers.net, decimals):
        added = ("The net prices of the items add up to", net)
        yield describe_mismatch(added, ("the net total is", numbers.net), decimals)
    gross = _add(row.gross for row in numbers.items)
    exact = [net + vat for vat in _add_vats(numbers.items)]
    if not _agrees(numbers.total, (gross, *exact), decimals):
        added = ("The gross prices of the items add up to", gross)
        yield describe_mismatch(added, ("the total is", numbers.total), decimals)
    if numbers.has_all_rates:
        yield from _check_rates(numbers, decimals)
        yield from _check_total(numbers, decimals)


def _check_rates(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    for line in numbers.rates:
        rows = [row for row in numbers.items if row.key == line.key]
        printed = _add(row.gross - row.net for row in rows)
        if not _agrees(line.vat, (printed, *_add_vats(rows)), decimals):
            name = line.code or f"{line.rate} %"
            added = (f"The VAT of the items with {name} adds up to", printed)
            yield describe_mismatch(added, ("its total is", line.vat), decimals)


def _check_total(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    """Compares the totals with each other. A total of zero is not rounded, such as the VAT of an exemption."""
    parts = [numbers.net, *(line.vat for line in numbers.rates)]
    both = _add(parts)
    if both != numbers.total:
        rounded = [amount for amount in (*parts, numbers.total) if amount]
        added = ("The net total and the VAT add up to", both)
        yield describe_mismatch(added, ("the total is", numbers.total), decimals, len(rounded))


def _add_vats(rows: Sequence[ItemNumbers]) -> tuple[Decimal, Decimal]:
    """Adds up the VAT of the printed net prices, and that of the exact ones."""
    vats = [row.exact_vats for row in rows]
    printed = _add(first for first, _ in vats)
    return printed, _add(second for _, second in vats)


def _agrees(printed: Decimal, candidates: Iterable[Decimal], decimals: int) -> bool:
    return any(is_rounding(printed, exact, decimals) for exact in candidates)


def _add(amounts: Iterable[Decimal]) -> Decimal:
    return sum(amounts, ZERO)
