"""Checks whether the amounts of a document agree. A contradiction changes no value.

The net amount of an item is the rounded product. Its VAT is right if it is rounded from the net amount or from the exact
product. A VAT or a gross amount that is one unit off can come from rounding in another order, which is a
`rounding_difference`. No allowance grows with the quantity.
"""

from collections import defaultdict
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import PERCENT, ROUNDING, ZERO, Mismatch, compare, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence
    from decimal import Decimal

# The VAT and the net amount, or the VAT and the gross amount.
IN_VAT = 2
# All three amounts of an item.
IN_GROSS = 3


class Rate(NamedTuple):
    """A rate in percent, or a code that says why there is none."""

    rate: Decimal | None
    code: str | None

    @property
    def part(self) -> Decimal:
        """The rate as a part of the net amount."""
        return (self.rate or ZERO) * PERCENT

    def __str__(self) -> str:
        """Names it in a message."""
        return self.code or f"{self.rate} %"


class Sums(NamedTuple):
    """The amounts of an item, of a group of them or of all."""

    net: Decimal
    vat: Decimal
    gross: Decimal


class ItemNumbers(NamedTuple):
    """The numbers of an item."""

    quantity: Decimal
    discount: Decimal
    unit_price: Decimal
    rate: Rate
    sums: Sums

    @property
    def product(self) -> Decimal:
        """The exact net amount."""
        return self.quantity * self.unit_price * (1 - self.discount * PERCENT)


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    groups: Sequence[tuple[Rate, Sums]]
    totals: Sums
    payable: Decimal
    decimals: int

    @property
    def has_proof(self) -> bool:
        """Tells whether there is an amount that can prove anything. A product of zero agrees with every column."""
        return any(item.product for item in self.items)


def find_mistakes(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for place, item in enumerate(numbers.items, start=1):
        yield from _check_item(item, place, numbers.decimals)
    yield from _check_groups(numbers)
    added = _add([sums for _, sums in numbers.groups])
    names = ("net amounts", "VAT amounts", "gross amounts")
    for name, amount, printed in zip(names, added, numbers.totals, strict=True):
        exact = (f"The {name} of the rates add up to", amount)
        yield from compare(exact, ("their total is", printed), numbers.decimals)
    total = ("The total of the gross amounts is", numbers.totals.gross)
    yield from compare(total, ("the amount payable is", numbers.payable), numbers.decimals)


def is_proved(numbers: Numbers | None, mistakes: Sequence[Mismatch]) -> bool:
    """Tells whether the amounts prove what each column is, although no label is known."""
    if numbers is None or not numbers.has_proof:
        return False
    return all(code == ROUNDING for code, _ in mistakes)


def _check_item(item: ItemNumbers, place: int, decimals: int) -> Iterator[Mismatch]:
    net, vat, gross = item.sums
    product, part = item.product, item.rate.part
    if not is_rounding(net, product, decimals):
        exact = (f"The unit price of item {place} times its quantity, less the discount, is", product)
        yield describe_mismatch(exact, ("its net amount is", net), decimals)
    rounded, exact_vat = net * part, product * part
    if not (is_rounding(vat, rounded, decimals) or is_rounding(vat, exact_vat, decimals)):
        exact = (f"The VAT rate of item {place} gives", rounded)
        yield describe_mismatch(exact, ("its VAT is", vat), decimals, IN_VAT if part else 0)
    if net + vat != gross:
        both = (f"The net amount and the VAT of item {place} add up to", net + vat)
        # Only if the gross amount comes from the exact product too.
        is_exact = part and is_rounding(gross, product * (1 + part), decimals)
        yield describe_mismatch(both, ("its gross amount is", gross), decimals, IN_GROSS if is_exact else 0)


def _check_groups(numbers: Numbers) -> Iterator[Mismatch]:
    items: defaultdict[Rate, list[Sums]] = defaultdict(list)
    for item in numbers.items:
        items[item.rate].append(item.sums)
    printed: Mapping[Rate, Sums] = dict(numbers.groups)
    is_doubled = len(printed) != len(numbers.groups)
    if is_doubled or items.keys() != printed.keys():
        yield Mismatch("vat_rates_differ", "The VAT rates in the summary are not those of the items.")
        return
    for rate, sums in printed.items():
        yield from _check_group(rate, sums, items[rate], numbers.decimals)


def _check_group(rate: Rate, sums: Sums, items: Sequence[Sums], decimals: int) -> Iterator[Mismatch]:
    added = _add(items)
    net = (f"The net amounts of the items with {rate} add up to", added.net)
    yield from compare(net, ("the summary says", sums.net), decimals)
    if added.vat != sums.vat:
        vat = (f"The VAT of the items with {rate} adds up to", added.vat)
        # The VAT can also come from the sum of the net amounts. Then only the rounding of each item is between them.
        exact_vat = sums.net * rate.part
        is_exact = rate.part and is_rounding(sums.vat, exact_vat, decimals)
        parts = 1 + len(items) if is_exact else 0
        yield describe_mismatch(vat, ("the summary says", sums.vat), decimals, parts)
    both = (f"The net amount and the VAT of the items with {rate} add up to", sums.net + sums.vat)
    yield from compare(both, ("their gross amount is", sums.gross), decimals)


def _add(rows: Sequence[Sums]) -> Sums:
    return Sums(
        net=sum((row.net for row in rows), ZERO),
        vat=sum((row.vat for row in rows), ZERO),
        gross=sum((row.gross for row in rows), ZERO),
    )
