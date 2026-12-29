"""Checks whether the numbers of a document agree. A contradiction changes no value.

The net price and the VAT of a row are rounded, and the VAT can come from a gross price, which is rounded too. So the VAT
of a correct row can be up to one unit off, which is a `rounding_difference`. All sums are those of the printed rows, so
any other difference is a mistake.
"""

from collections import Counter
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import ZERO, Allowed, TaxedRow, check_row, compare

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import Mismatch

# The VAT and the net price, or the VAT and the gross price.
ALLOWED = Allowed(vat=2)


class ItemNumbers(NamedTuple):
    """The numbers of a row. A code has no rate."""

    quantity: Decimal
    unit_price: Decimal
    net: Decimal
    rate: Decimal | None
    code: str | None
    vat: Decimal
    gross: Decimal

    @property
    def row(self) -> TaxedRow:
        """The numbers that are checked together."""
        amounts = (self.net, self.vat, self.gross)
        return TaxedRow(self.quantity, self.unit_price, self.rate, *amounts)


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
        yield from check_row(item.row, number, decimals, ALLOWED)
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
