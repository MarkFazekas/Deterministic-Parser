"""Checks whether the numbers of a document agree. A contradiction changes no value.

The prices of the layout include the VAT, and the other amounts of a row come from them. So the net price is no exact
product of the unit price, which is rounded after it. All sums are those of the printed rows.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001.codes import DECIMALS
from deterministic_parser.schemas.sums import PERCENT, ZERO, Mismatch, compare, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence
    from decimal import Decimal

ROUNDED_CURRENCY = "HUF"
ROUNDED_TO = 10


class ItemNumbers(NamedTuple):
    """The numbers of a row."""

    quantity: Decimal
    rate: Decimal
    unit_price: Decimal
    net: Decimal
    vat: Decimal
    gross: Decimal

    def find_mismatches(self, number: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number."""
        # Only the unit price is rounded here, so the allowed difference does not depend on the quantity.
        price = self.net / self.quantity
        if not is_rounding(price, self.unit_price, DECIMALS):
            part = (f"The net price of item {number} divided by its quantity is", round(price, DECIMALS))
            yield describe_mismatch(part, ("its unit price is", self.unit_price), DECIMALS)
        share = self.rate * PERCENT
        # The VAT of the printed net price, of the exact product, or the one in the gross price.
        exact = (
            self.net * share,
            self.quantity * self.unit_price * share,
            self.gross - self.gross / (1 + share),
        )
        if not any(is_rounding(vat, self.vat, DECIMALS) for vat in exact):
            expected = (f"The VAT rate of item {number} gives", round(exact[0], DECIMALS))
            yield describe_mismatch(expected, ("its VAT is", self.vat), DECIMALS)
        both = (f"The net price and the VAT of item {number} add up to", self.net + self.vat)
        yield from compare(both, ("its price with VAT is", self.gross), DECIMALS)


class RateNumbers(NamedTuple):
    """A line of the VAT summary."""

    rate: Decimal
    net: Decimal
    vat: Decimal


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    gross: Decimal
    rounding: Decimal
    total: Decimal
    currency: str
    rates: Sequence[RateNumbers]

    @property
    def has_rates_without_sign(self) -> bool:
        """Tells whether the VAT summary leaves out the minus of amounts below zero."""
        added = add(self.items, "net") + add(self.items, "vat")
        lowest = [min(line.net, line.vat) for line in self.rates]
        return added < 0 <= min(lowest, default=ZERO)


def find_mismatches(numbers: Numbers) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for number, item in enumerate(numbers.items, start=1):
        yield from item.find_mismatches(number)
    gross = ("The prices of the items with VAT add up to", add(numbers.items, "gross"))
    yield from compare(gross, ("their sum is", numbers.gross), DECIMALS)
    yield from check_total(numbers)
    yield from _check_rates(numbers)


def check_total(numbers: Numbers) -> Iterator[Mismatch]:
    """Compares the amount to pay with the sum and the rounding."""
    total = ("the amount to pay is", numbers.total)
    rounded = ("The sum of the items and the rounding add up to", numbers.gross + numbers.rounding)
    yield from compare(rounded, total, DECIMALS)
    if numbers.rounding and not _is_to_tens(numbers):
        tens = (numbers.gross / ROUNDED_TO).quantize(ZERO) * ROUNDED_TO
        usual = tens if numbers.currency == ROUNDED_CURRENCY else numbers.gross
        yield from compare(("The usual rounding of the sum of the items gives", usual), total, DECIMALS)


def _is_to_tens(numbers: Numbers) -> bool:
    """Tells whether the rounding is the one to whole tens. Only forints are rounded."""
    is_near = abs(numbers.rounding) * 2 <= ROUNDED_TO
    return is_near and numbers.currency == ROUNDED_CURRENCY and numbers.total % ROUNDED_TO == 0


def _check_rates(numbers: Numbers) -> Iterator[Mismatch]:
    """Compares the VAT summary with the rows of each rate."""
    sign = -1 if numbers.has_rates_without_sign else 1
    rates = [item.rate for item in numbers.items]
    rates += [line.rate for line in numbers.rates]
    for rate in dict.fromkeys(rates):
        items = [item for item in numbers.items if item.rate == rate]
        lines = [line for line in numbers.rates if line.rate == rate]
        name = f"of the items with the VAT rate {rate} %"
        net = (f"The net prices {name} add up to", add(items, "net"))
        base = ("their tax base is", sign * add(lines, "net"))
        yield from compare(net, base, DECIMALS)
        vat = (f"The VAT {name} adds up to", add(items, "vat"))
        printed_vat = ("its sum is", sign * add(lines, "vat"))
        yield from compare(vat, printed_vat, DECIMALS)


def add(rows: Iterable[ItemNumbers | RateNumbers], name: str) -> Decimal:
    """Adds up one column of some rows."""
    return sum((getattr(row, name) for row in rows), ZERO)
