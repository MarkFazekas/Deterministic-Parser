"""Checks whether the amounts of the items and the totals agree. A contradiction changes no value.

The VAT of a rate is the rounded one of its tax base. So the rounded VAT of the items can add up to more or less, and then
the item with the largest tax base takes the difference. The amounts of the rate prove how much this is.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.postal_services.v0001.amounts import add
from deterministic_parser.schemas.sums import (
    PERCENT,
    ROUNDING,
    ZERO,
    compare,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.invoice.postal_services.v0001.amounts import (
        Amounts,
        ItemNumbers,
        Numbers,
        RateNumbers,
    )
    from deterministic_parser.schemas.sums import Mismatch

    type Numbered = tuple[int, ItemNumbers]

# In units of the last decimal. Most originals have a difference of one, so it causes no warning. One of up to five
# causes a warning that says it is a rounding, and a larger one is a mistake, however many items there are.
USUAL_DIFFERENCE = 1
MOST_DIFFERENCE = 5
# Each rounded amount explains half a unit, and the VAT of the item itself is rounded too.
USUALLY_ROUNDED = 2 * USUAL_DIFFERENCE + 1
MOST_ROUNDED = 2 * MOST_DIFFERENCE + 1
WORDS = MappingProxyType(
    {
        "net": "net amounts",
        "discount": "discounts",
        "surcharge": "surcharges",
        "vat_base": "tax bases",
        "vat": "VAT amounts",
        "gross": "gross amounts",
    }
)


def is_proof(numbers: Numbers) -> bool:
    """Tells whether the amounts agree and are not only zeros, so that they show what is what without any label."""
    mistakes = [code for code, _ in find_mistakes(numbers) if code != ROUNDING]
    amounts = [item.amounts.gross for item in numbers.items]
    return bool(amounts) and all(amounts) and not mistakes


def find_mistakes(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    decimals = numbers.decimals
    for number, item in enumerate(numbers.items, start=1):
        yield from _check_item(item, number, decimals)
    rates = [taxed.rate for taxed in numbers.items]
    rates += [printed.rate for printed in numbers.rates]
    for rate in dict.fromkeys(rates):
        yield from _check_rate(rate, numbers)
    rows = add([row.amounts for row in numbers.rates])
    yield from _compare_all("of the rates", rows, "their total is", numbers.total, decimals)
    total = ("The gross total is", numbers.total.gross)
    yield from compare(total, ("the grand total is", numbers.grand_total), decimals)


def _check_item(item: ItemNumbers, number: int, decimals: int) -> Iterator[Mismatch]:
    """Checks everything but the VAT, which needs the other items."""
    amounts = item.amounts
    product = item.quantity * item.unit_price / item.price_quantity
    if not is_rounding(product, amounts.net, decimals):
        words = f"The price of item {number} for its quantity is"
        yield describe_mismatch((words, product), ("its net amount is", amounts.net), decimals)
    yield from _check_sums(amounts, f"item {number}", decimals)


def _check_sums(amounts: Amounts, name: str, decimals: int) -> Iterator[Mismatch]:
    base = amounts.net - amounts.discount + amounts.surcharge
    first = (f"The net amount of {name}, less the discount and with the surcharge, is", base)
    yield from compare(first, ("the tax base is", amounts.vat_base), decimals)
    gross = amounts.vat_base + amounts.vat
    both = (f"The tax base and the VAT of {name} add up to", gross)
    yield from compare(both, ("the gross amount is", amounts.gross), decimals)


def _check_rate(rate: Decimal, numbers: Numbers) -> Iterator[Mismatch]:
    decimals = numbers.decimals
    numbered = enumerate(numbers.items, start=1)
    items = [each for each in numbered if each[1].rate == rate]
    row = add([printed.amounts for printed in _list_rows(rate, numbers)])
    added = add([item.amounts for _, item in items])
    yield from _compare_all(f"of the items with {rate} %", added, "the row of the rate says", row, decimals)
    yield from _check_sums(row, f"the rate {rate} %", decimals)
    exact = row.vat_base * rate * PERCENT
    has_wrong_vat = not is_rounding(exact, row.vat, decimals)
    if has_wrong_vat:
        words = f"The VAT of the tax base with {rate} % is"
        yield describe_mismatch((words, exact), ("the row of the rate says", row.vat), decimals)
    is_settled = added.vat == row.vat and not has_wrong_vat
    yield from _check_vat(items, decimals, is_settled=is_settled)


def _list_rows(rate: Decimal, numbers: Numbers) -> Sequence[RateNumbers]:
    return [row for row in numbers.rates if row.rate == rate]


def _check_vat(items: Sequence[Numbered], decimals: int, *, is_settled: bool) -> Iterator[Mismatch]:
    """Checks the VAT of the items of a rate. The amounts of the rate can prove that one of them takes a difference."""
    others = [each for each in items if not _is_rounded(each[1], decimals)]
    bases = [item.amounts.vat_base for _, item in items]
    changed = [item.amounts.vat_base for _, item in others]
    takes_difference = is_settled and changed == [max(bases, default=ZERO)]
    for number, item in others:
        exact = _find_exact_vat(item)
        printed = ("its VAT is", item.amounts.vat)
        is_usual = is_rounding(exact, printed[1], decimals, USUALLY_ROUNDED)
        if not takes_difference or not is_usual:
            gives = (f"The VAT rate of item {number} gives", exact)
            yield describe_mismatch(gives, printed, decimals, MOST_ROUNDED if takes_difference else 0)


def _is_rounded(item: ItemNumbers, decimals: int) -> bool:
    return is_rounding(_find_exact_vat(item), item.amounts.vat, decimals)


def _find_exact_vat(item: ItemNumbers) -> Decimal:
    return item.amounts.vat_base * item.rate * PERCENT


def _compare_all(name: str, added: Amounts, words: str, printed: Amounts, decimals: int) -> Iterator[Mismatch]:
    pairs = zip(added._asdict().items(), printed, strict=True)
    for (column, amount), other in pairs:
        first = (f"The {WORDS[column]} {name} add up to", amount)
        yield from compare(first, (words, other), decimals)
