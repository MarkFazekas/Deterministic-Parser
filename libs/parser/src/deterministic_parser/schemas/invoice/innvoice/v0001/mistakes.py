"""Checks whether the amounts of a document agree. A contradiction changes no value.

All originals agree to the last digit, so every difference is a mistake and none a usual rounding.
"""

from collections import defaultdict
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import ZERO, Mismatch, TaxedRow, check_row, compare

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.invoice.innvoice.v0001.values import Rate

    # What a message says about other amounts, and these amounts.
    Printed = tuple[str, "Sums"]


class Sums(NamedTuple):
    """The amounts of an item, of a rate or of all."""

    net: Decimal
    vat: Decimal
    gross: Decimal


# The words for them in a message.
NAMES = ("net amounts", "VAT amounts", "gross amounts")


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[tuple[Rate, TaxedRow]]
    rates: Sequence[tuple[Rate, Sums]]
    totals: Sums
    payable: Decimal
    decimals: int

    @property
    def has_proof(self) -> bool:
        """Tells whether there is an amount that can prove anything. A product of zero agrees with every column."""
        return any(row.product for _, row in self.items)


def find_mistakes(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    decimals = numbers.decimals
    for place, (_, row) in enumerate(numbers.items, start=1):
        yield from check_row(row, place, decimals)
    yield from _check_rates(numbers)
    added = _add([sums for _, sums in numbers.rates])
    yield from _compare_all("The {} of the rates add up to", added, ("their total is", numbers.totals), decimals)
    total = ("The total of the gross amounts is", numbers.totals.gross)
    yield from compare(total, ("the amount payable is", numbers.payable), decimals)


def _check_rates(numbers: Numbers) -> Iterator[Mismatch]:
    items: defaultdict[Rate, list[Sums]] = defaultdict(list)
    for rate, row in numbers.items:
        sums = Sums(row.net, row.vat, row.gross)
        items[rate].append(sums)
    printed = dict(numbers.rates)
    is_doubled = len(printed) != len(numbers.rates)
    if is_doubled or items.keys() != printed.keys():
        yield Mismatch("vat_rates_differ", "The VAT rates in the summary are not those of the items.")
        return
    for rate, stated in printed.items():
        words = f"The {{}} of the items with {rate} add up to"
        added = _add(items[rate])
        yield from _compare_all(words, added, ("the summary says", stated), numbers.decimals)


def _compare_all(words: str, added: Sums, printed: Printed, decimals: int) -> Iterator[Mismatch]:
    others, sums = printed
    for name, amount, other in zip(NAMES, added, sums, strict=True):
        first = (words.format(name), amount)
        yield from compare(first, (others, other), decimals)


def _add(rows: Sequence[Sums]) -> Sums:
    return Sums(
        net=sum((row.net for row in rows), ZERO),
        vat=sum((row.vat for row in rows), ZERO),
        gross=sum((row.gross for row in rows), ZERO),
    )
