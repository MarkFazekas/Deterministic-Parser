"""Checks whether the numbers of a document agree. A contradiction changes no value.

The service calculates with decimals and prints whole amounts, so each printed amount is up to a half off, and the rows
of a correct document do not add up exactly. What the layout does in most documents gives no warning. What rounding can
explain only if nearly all amounts were rounded the same way is a `rounding_difference`, because a wrong digit could
hide there. Everything else is a mistake.
"""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schemas.sums import Mismatch, Named

    type Key = tuple[Decimal | None, str | None]

DECIMALS = 0
# The service rounds each amount of a row to two decimals before it adds them up: half a hundredth.
ROW_ROUNDING = HALF * PERCENT
# The originals show single pieces only. Beyond so many, a rounded unit price would explain too much without a word.
FEW_PIECES = Decimal(10)


class Tolerance(NamedTuple):
    """How far two numbers can be from each other."""

    # Less than this is what the layout does in most documents.
    usual: Decimal
    # Up to this, rounding alone can explain it.
    possible: Decimal

    def compare(self, first: Named, second: Named) -> Iterator[Mismatch]:
        """Describes two numbers that are not as near to each other as usual."""
        if abs(first[1] - second[1]) >= self.usual:
            yield describe_mismatch(first, second, DECIMALS, self.possible / HALF)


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
    def factor(self) -> Decimal:
        """The part of the net price that the VAT is."""
        return (self.rate or ZERO) * PERCENT

    def find_mismatches(self, number: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number."""
        pieces = abs(self.quantity)
        # The unit price is up to a half off for each piece, and the net price is rounded too.
        usual = HALF * min(pieces, FEW_PIECES) + HALF
        possible = HALF * pieces + HALF
        tolerance = Tolerance(usual, possible + ROW_ROUNDING)
        price = (f"The unit price of item {number} times its quantity is", self.quantity * self.unit_price)
        yield from tolerance.compare(price, ("its net price is", self.net))
        # Both are up to a half off, and the VAT of the net price with it.
        rounded = HALF * (1 + self.factor) + HALF
        both = (f"The net price and the VAT of item {number} are", self.net * (1 + self.factor))
        tolerance = Tolerance(rounded, rounded + ROW_ROUNDING)
        yield from tolerance.compare(both, ("its gross price is", self.gross))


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


def find_mismatches(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    items = numbers.items
    for number, item in enumerate(items, start=1):
        yield from item.find_mismatches(number)
    tolerance = _allow_for_rows(len(items))
    net_prices = [row.net for row in items]
    gross_prices = [row.gross for row in items]
    net = ("The net prices of the items add up to", sum(net_prices, ZERO))
    yield from tolerance.compare(net, ("the net total is", numbers.net))
    gross = ("The gross prices of the items add up to", sum(gross_prices, ZERO))
    yield from tolerance.compare(gross, ("the total is", numbers.total))
    if numbers.has_all_rates:
        for line in numbers.rates:
            rows = [row for row in items if row.key == line.key]
            yield from _check_rate(line, rows)
        yield from _check_total(numbers)


def _allow_for_rows(count: int, factor: Decimal | int = 1) -> Tolerance:
    """Allows for the rounding of some rows, whose amounts are multiplied by a factor, and for that of their total.

    Each row is up to a half off, but some up and some down. So the sum of many is hardly ever further off than the root
    of their number, which is three and a half times the usual error.
    """
    each = HALF * count
    usual = min(each, Decimal(count).sqrt())
    possible = each * factor + ROW_ROUNDING * count
    return Tolerance(usual * factor + HALF, possible + HALF)


def _check_rate(line: RateNumbers, rows: Sequence[ItemNumbers]) -> Iterator[Mismatch]:
    factor = rows[0].factor
    name = line.code or f"{line.rate} %"
    net_prices = [row.net for row in rows]
    added = (f"The VAT of the net prices with {name} adds up to", sum(net_prices, ZERO) * factor)
    tolerance = _allow_for_rows(len(rows), factor)
    yield from tolerance.compare(added, ("its total is", line.vat))


def _check_total(numbers: Numbers) -> Iterator[Mismatch]:
    """Compares the totals with each other. In all originals they agree exactly. A total of zero is not rounded."""
    parts = [numbers.net, *(line.vat for line in numbers.rates)]
    both = sum(parts, ZERO)
    if both != numbers.total:
        rounded = [amount for amount in (*parts, numbers.total) if amount]
        added = ("The net total and the VAT add up to", both)
        yield describe_mismatch(added, ("the total is", numbers.total), DECIMALS, len(rounded))
