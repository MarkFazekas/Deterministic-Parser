"""Checks whether the amounts of a document agree. A contradiction changes no value.

All originals agree to the last digit, so every difference is a mistake and none a usual rounding.
"""

from collections import defaultdict
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.tensoft.v0001.values import DECIMALS
from deterministic_parser.schemas.sums import ZERO, Mismatch, TaxedRow, check_row, compare

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal


class Sums(NamedTuple):
    """The amounts of an item, of a rate or of all."""

    net: Decimal
    vat: Decimal
    gross: Decimal


# The words for them in a message.
NAMES = ("net amounts", "VAT amounts", "gross amounts")


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[TaxedRow]
    # Each with its rate.
    rates: Sequence[tuple[Decimal, Sums]]
    totals: Sums
    payable: Decimal

    @property
    def has_proof(self) -> bool:
        """Tells whether there is an amount that can prove anything. A product of zero agrees with every column."""
        return any(row.product for row in self.items)


def find_mistakes(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for place, row in enumerate(numbers.items, start=1):
        yield from check_row(row, place, DECIMALS)
    yield from _check_rates(numbers)
    added = _add([sums for _, sums in numbers.rates])
    yield from _compare_all("The {} of the rates add up to", added, "their total is", numbers.totals)
    total = ("The total of the gross amounts is", numbers.totals.gross)
    yield from compare(total, ("the amount payable is", numbers.payable), DECIMALS)


def _check_rates(numbers: Numbers) -> Iterator[Mismatch]:
    items: defaultdict[Decimal | None, list[Sums]] = defaultdict(list)
    for row in numbers.items:
        sums = Sums(row.net, row.vat, row.gross)
        items[row.rate].append(sums)
    printed = dict(numbers.rates)
    is_doubled = len(printed) != len(numbers.rates)
    if is_doubled or items.keys() != printed.keys():
        yield Mismatch("vat_rates_differ", "The VAT rates below the items are not those of the items.")
        return
    for rate, stated in printed.items():
        words = f"The {{}} of the items with {rate} % add up to"
        yield from _compare_all(words, _add(items[rate]), "the row below them says", stated)


def _compare_all(words: str, added: Sums, others: str, printed: Sums) -> Iterator[Mismatch]:
    for name, amount, stated in zip(NAMES, added, printed, strict=True):
        calculated = (words.format(name), amount)
        yield from compare(calculated, (others, stated), DECIMALS)


def _add(rows: Sequence[Sums]) -> Sums:
    return Sums(
        net=sum((row.net for row in rows), ZERO),
        vat=sum((row.vat for row in rows), ZERO),
        gross=sum((row.gross for row in rows), ZERO),
    )
