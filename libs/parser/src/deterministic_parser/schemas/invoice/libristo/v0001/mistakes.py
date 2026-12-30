"""Checks whether the amounts of a document agree. A contradiction changes no value.

All originals agree to the last digit, so every difference is a mistake and none a usual rounding.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.values import DECIMALS
from deterministic_parser.schemas.sums import ZERO, compare

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schemas.invoice.libristo.v0001.summary import Converted
    from deterministic_parser.schemas.sums import Mismatch

CENT = Decimal("0.01")
# This currency has no small coins, so a total ends with 0 or 5. No rounding to that is larger.
WITHOUT_COINS = "Ft"
LARGEST_ROUNDING = Decimal("2.50")


class Numbers(NamedTuple):
    """All numbers of a document."""

    quantities: Sequence[Decimal]
    # Of the items and the last rows.
    amounts: Sequence[Decimal]
    rounding: Decimal
    symbol: str
    total: Decimal
    # An order has none of the others.
    paid: Decimal | None = None
    due: Decimal | None = None
    summary: Converted | None = None
    goods_count: Decimal | None = None


def find_mistakes(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    total = numbers.total
    added = sum(numbers.amounts, ZERO)
    yield from compare(("The rows add up to", added), ("the total is", total), DECIMALS)
    if numbers.paid is not None and numbers.due is not None:
        left = ("The total and the paid amount add up to", total + numbers.paid)
        yield from compare(left, ("the amount to pay is", numbers.due), DECIMALS)
    if numbers.symbol == WITHOUT_COINS and abs(numbers.rounding) > LARGEST_ROUNDING:
        largest = ("The largest rounding to 5 forints is", LARGEST_ROUNDING)
        yield from compare(largest, ("the rounding is", numbers.rounding), DECIMALS)
    if numbers.goods_count is not None:
        goods = ("The quantities add up to", sum(numbers.quantities, ZERO))
        yield from compare(goods, ("the number of goods is", numbers.goods_count), 0)
    if numbers.summary:
        yield from _check_summary(numbers.summary, numbers.amounts)


def _check_summary(summary: Converted, amounts: Sequence[Decimal]) -> Iterator[Mismatch]:
    """Converts each row and rounds it before it is added, as the originals do.

    The converted total can be a cent off, so it would not tell a wrong digit from a rounding.
    """
    net = summary.net.amount
    converted = [(amount * summary.factor).quantize(CENT, ROUND_HALF_UP) for amount in amounts]
    rows = ("The rows in the currency of the VAT summary add up to", sum(converted, ZERO))
    yield from compare(rows, ("its net amount is", net), DECIMALS)
    yield from compare(("The VAT rate of 0 % gives", ZERO), ("the VAT is", summary.vat), DECIMALS)
    both = ("The net amount and the VAT of the summary add up to", net + summary.vat)
    yield from compare(both, ("its gross amount is", summary.gross), DECIMALS)
