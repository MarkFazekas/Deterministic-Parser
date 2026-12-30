"""Checks whether the amounts of a document agree. A contradiction changes no value.

The amounts of the items and the subtotals are exact. The totals are not: the net total, the VAT total and the two amounts
of each rate are rounded on their own. So two of them can add up to one unit more or less than the third one, which is a
`rounding_difference` and never grows with the number of items.

The net amount of calls follows the exact time and not the printed duration, so their product is only near the amount.
What proves such an item are its VAT, its gross amount and the subtotals.
"""

from collections import defaultdict
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.arithmetic import ItemNumbers, Sums, Totals, add
from deterministic_parser.schemas.invoice.netfone.v0001.values import AMOUNT_DECIMALS
from deterministic_parser.schemas.sums import (
    ROUNDING,
    ZERO,
    Mismatch,
    TaxedRow,
    check_row,
    check_vat,
    compare,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    type Named = tuple[str, Decimal]

# Two rounded amounts together can be one unit off.
IN_TOTALS = 2
NAMES = ("net amounts", "VAT amounts", "gross amounts")
# The exact time of calls differs from the printed one by a second or two. More than both of these is no rounding.
MOST_SECONDS = 6
MOST_PART = Decimal("0.1")
SECONDS = 60


class Subtotal(NamedTuple):
    """The number of a contract or a phone number, the sums of its items and its printed subtotals."""

    number: str
    items: Sums
    printed: Sums


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    subtotals: Sequence[Subtotal]
    totals: Totals | None

    @property
    def is_proof(self) -> bool:
        """Tells whether they agree and are not only zeros, so that they show what is what without any label."""
        has_amount = any(item.sums.gross for item in self.items)
        mistakes = (code for code, _ in find_mistakes(self) if code != ROUNDING)
        return self.totals is not None and has_amount and not any(mistakes)


def find_mistakes(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for place, item in enumerate(numbers.items, start=1):
        yield from _check_item(item, place)
    for subtotal in numbers.subtotals:
        yield from _check_subtotal(subtotal)
    if numbers.totals:
        yield from _check_totals(numbers.items, numbers.totals)
        yield from _check_rates(numbers.items, numbers.totals)


def find_doubtful_durations(items: Sequence[ItemNumbers]) -> Iterator[int]:
    """Finds the items whose duration and unit price do not lead to the amount, by their places from 0 on."""
    for place, item in enumerate(items):
        gap = abs(item.product - item.sums.net)
        is_long = gap * SECONDS > abs(item.unit_price) * MOST_SECONDS
        is_large = gap > abs(item.sums.net) * MOST_PART
        if item.quantity.is_duration and is_long and is_large:
            yield place


def _check_subtotal(subtotal: Subtotal) -> Iterator[Mismatch]:
    amounts = zip(NAMES, subtotal.items, subtotal.printed, strict=True)
    for name, added, printed in amounts:
        exact = (f"The {name} of the items of {subtotal.number} add up to", added)
        yield from compare(exact, ("the subtotal is", printed), AMOUNT_DECIMALS)


def _check_item(item: ItemNumbers, place: int) -> Iterator[Mismatch]:
    quantity = item.quantity.amount
    row = TaxedRow(quantity, item.unit_price, item.rate, *item.sums)
    if item.quantity.is_duration:
        # The product of the printed duration is not exact.
        exact_vat = row.net * row.part
        yield from check_vat(row, place, AMOUNT_DECIMALS, [exact_vat])
    else:
        yield from check_row(row, place, AMOUNT_DECIMALS)


def _check_totals(items: Sequence[ItemNumbers], totals: Totals) -> Iterator[Mismatch]:
    """Compares the totals with the items, with each other and with those that are printed again below them."""
    rounding = totals.rounding or ZERO
    rows = [item.sums for item in items]
    added = add([*rows, Sums(rounding, ZERO, rounding)])
    printed = totals.sums
    yield from _check_rounded("The net amounts", added.net, printed.net, totals)
    yield from _check_rounded("The VAT amounts", added.vat, printed.vat, totals)
    total = ("the total is", printed.gross)
    exact = [
        (("The gross amounts and the rounding add up to", added.gross), total),
        (("The invoice value before tax is", totals.net), ("the net total is", printed.net)),
        (("The total invoice value is", totals.gross), total),
        (("The amount to pay should be", max(printed.gross, ZERO)), ("it is", totals.payable)),
    ]
    for first, second in exact:
        yield from compare(first, second, totals.decimals)
    both = ("The net total and the VAT total add up to", printed.net + printed.vat)
    yield from _compare_rounded(both, total, totals)


def _check_rates(items: Sequence[ItemNumbers], totals: Totals) -> Iterator[Mismatch]:
    rows: defaultdict[Decimal, list[Sums]] = defaultdict(list)
    for item in items:
        rows[item.rate].append(item.sums)
    if totals.rounding is not None:
        # The summary has a line for the rate of the rounding too.
        rows[ZERO].append(Sums(totals.rounding, ZERO, totals.rounding))
    if sorted(rows) != sorted(line.rate for line in totals.rates):
        yield Mismatch("vat_rates_differ", "The VAT rates in the tax summary are not those of the items.")
        return
    for rate, net, vat in totals.rates:
        added = add(rows[rate])
        yield from _check_rounded(f"The net amounts with {rate} % VAT", added.net, net, totals)
        yield from _check_rounded(f"The VAT amounts with {rate} % VAT", added.vat, vat, totals)
    lines = add(line.sums for line in totals.rates)
    net_sum = ("The net amounts of the rates add up to", lines.net)
    yield from _compare_rounded(net_sum, ("their total is", totals.sums.net), totals)
    vat_sum = ("The VAT amounts of the rates add up to", lines.vat)
    yield from _compare_rounded(vat_sum, ("their total is", totals.sums.vat), totals)


def _check_rounded(words: str, added: Decimal, printed: Decimal, totals: Totals) -> Iterator[Mismatch]:
    """Describes a sum of exact amounts that is not the printed one after rounding."""
    if not is_rounding(added, printed, totals.decimals):
        first = (f"{words} add up to", added)
        yield describe_mismatch(first, ("the summary says", printed), totals.decimals)


def _compare_rounded(first: Named, second: Named, totals: Totals) -> Iterator[Mismatch]:
    """Describes two sums of rounded amounts that differ. One unit of the last decimal is a rounding."""
    if first[1] != second[1]:
        yield describe_mismatch(first, second, totals.decimals, IN_TOTALS)
