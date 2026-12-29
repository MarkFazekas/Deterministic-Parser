"""Checks whether the amounts of a document agree."""

from collections import defaultdict
from decimal import Decimal
from typing import TYPE_CHECKING

from deterministic_parser.schemas.sums import PERCENT, ZERO, Mismatch, compare, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schemas.invoice.nav_online.v0001.amounts import ItemAmounts, Totals
    from deterministic_parser.schemas.invoice.nav_online.v0001.values import VatRate


def find_mistakes(items: Sequence[ItemAmounts] | None, totals: Totals, decimals: int) -> Iterator[Mismatch]:
    """Describes everything that does not agree. Without clear items, only the summary is checked."""
    if items is not None:
        yield from _check_items(items, totals, decimals)
    vat = sum((amount for _, amount in totals.groups), ZERO)
    yield from compare(("The VAT of the rates adds up to", vat), ("the VAT total is", totals.vat), decimals)
    gross = totals.net + totals.vat
    yield from compare(("The net total and the VAT add up to", gross), ("the gross total is", totals.gross), decimals)
    total = ("The gross total is", totals.gross)
    yield from compare(total, ("the amount payable is", totals.payable), decimals)


def _check_items(items: Sequence[ItemAmounts], totals: Totals, decimals: int) -> Iterator[Mismatch]:
    for number, item in enumerate(items, start=1):
        yield from _check_item(item, number, decimals)
    net = sum((each.net for each in items), ZERO)
    yield from compare(("The net amounts of the items add up to", net), ("the net total is", totals.net), decimals)
    yield from _check_groups(items, totals, decimals)


def _check_item(item: ItemAmounts, number: int, decimals: int) -> Iterator[Mismatch]:
    product = item.unit_price * item.quantity
    if not is_rounding(item.net, product, decimals):
        exact = (f"The unit price of item {number} times its quantity is", product)
        yield describe_mismatch(exact, ("its net amount is", item.net), decimals)
    part = (item.vat_rate.rate or ZERO) * PERCENT
    # The VAT can come from the net amount or from the exact product.
    possible = [item.net * part, product * part]
    if not any(is_rounding(item.vat, vat, decimals) for vat in possible):
        exact = (f"The VAT rate of item {number} gives", possible[0])
        yield describe_mismatch(exact, ("its VAT is", item.vat), decimals)
    both = (f"The net amount and the VAT of item {number} add up to", item.net + item.vat)
    yield from compare(both, ("its gross amount is", item.gross), decimals)


def _check_groups(items: Sequence[ItemAmounts], totals: Totals, decimals: int) -> Iterator[Mismatch]:
    sums: defaultdict[VatRate, Decimal] = defaultdict(Decimal)
    for item in items:
        sums[item.vat_rate] += item.vat
    printed: Mapping[VatRate, Decimal] = dict(totals.groups)
    are_unique = len(printed) == len(totals.groups)
    if sums.keys() != printed.keys() or not are_unique:
        yield Mismatch("vat_rates_differ", "The VAT rates in the summary are not those of the items.")
        return
    for rate, amount in printed.items():
        name = rate.code or f"{rate.rate} %"
        items_sum = (f"The VAT of the items with {name} adds up to", sums[rate])
        yield from compare(items_sum, ("the summary says", amount), decimals)
