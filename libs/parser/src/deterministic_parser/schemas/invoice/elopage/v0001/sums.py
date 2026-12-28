"""Checks whether the amounts add up. It allows what the rounding of each printed amount makes of them."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.elopage.v0001.amounts import (
    Money,
    parse_money,
    parse_number,
    parse_price,
    parse_rate,
)
from deterministic_parser.schemas.invoice.elopage.v0001.table import AMOUNT, GROSS_PRICE, NET_PRICE, QUANTITY, VAT_RATE
from deterministic_parser.schemas.invoice.elopage.v0001.totals import NET, RATE, VAT

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
    from deterministic_parser.schemas.invoice.elopage.v0001.rows import Cells
    from deterministic_parser.schemas.invoice.elopage.v0001.table import Row
    from deterministic_parser.schemas.invoice.elopage.v0001.totals import Totals

ZERO = Decimal(0)
HALF = Decimal("0.5")
PERCENT = Decimal("0.01")


class NotUnderstoodError(ValueError):
    """An amount is not clear, so nothing can be checked."""


class RowAmounts(NamedTuple):
    """The numbers of a row."""

    quantity: Decimal
    net: Money
    factor: Decimal
    gross: Decimal
    amount: Decimal

    def find_mistakes(self, half: Decimal) -> Iterator[str]:
        """Describes what does not agree. `half` is half of the smallest amount of the currency."""
        exact = self.net.amount * self.factor
        # The net price may be rounded too, at its last decimal.
        last_digit = Decimal(1).scaleb(-self.net.decimals)
        doubt = last_digit * HALF * self.factor
        if abs(exact - self.gross) > half + doubt:
            yield "The gross price of row {number} is not its net price with the VAT."
        from_gross = abs(self.gross * self.quantity - self.amount)
        from_net = abs(exact * self.quantity - self.amount)
        largest = half + doubt * abs(self.quantity)
        if from_gross > half and from_net > largest:
            yield "The amount of row {number} is not its gross price times its quantity."


class RateAmounts(NamedTuple):
    """The numbers of a row of the small table. Their total has no rate."""

    rate: Decimal
    net: Decimal
    vat: Decimal


class Sums(NamedTuple):
    """The amounts of an invoice."""

    rows: Sequence[RowAmounts]
    rates: Sequence[RateAmounts]
    both: RateAmounts
    total: Money


def find_mistakes(rows: Sequence[Row], totals: Totals) -> list[str] | None:
    """Describes what does not agree, or returns nothing if an amount is missing or not understood."""
    if not totals.sums:
        return None
    try:
        sums = Sums(
            [_read_row(row.cells) for row in rows],
            [_read_rate(cells) for cells in totals.rates],
            _read_rate(totals.sums),
            totals.total.money,
        )
    except NotUnderstoodError:
        return None
    return [*_check_rows(sums), *_check_totals(sums)]


def _check_rows(sums: Sums) -> Iterator[str]:
    half = _get_unit(sums) * HALF
    for number, row in enumerate(sums.rows, start=1):
        for mistake in row.find_mistakes(half):
            yield mistake.format(number=number)


def _check_totals(sums: Sums) -> Iterator[str]:
    total = sums.total.amount
    if sum((row.amount for row in sums.rows), ZERO) != total:
        yield "The rows do not add up to the total."
    if sums.both.net + sums.both.vat != total:
        yield "The net sum and the VAT do not add up to the total."
    net_sum = sum((row.net for row in sums.rates), ZERO)
    vat_sum = sum((row.vat for row in sums.rates), ZERO)
    if net_sum != sums.both.net:
        yield "The net sums of the VAT rates do not add up to their total."
    if vat_sum != sums.both.vat:
        yield "The VAT of the VAT rates does not add up to its total."
    # Each row can be rounded before the VAT is added up.
    tolerance = _get_unit(sums) * (len(sums.rows) + 1)
    for rate, net, vat in sums.rates:
        if abs(net * rate * PERCENT - vat) > tolerance:
            yield f"The VAT is not {rate} % of its net sum."


def _get_unit(sums: Sums) -> Decimal:
    """Returns the smallest amount that is printed, such as a cent."""
    return Decimal(1).scaleb(-sums.total.unit)


def _read_row(cells: Cells) -> RowAmounts:
    rate = _expect(parse_rate(cells[VAT_RATE].text.rstrip(" *")))
    return RowAmounts(
        quantity=_expect(parse_number(cells[QUANTITY].text)),
        net=_expect(parse_price(cells[NET_PRICE].text)),
        factor=1 + rate * PERCENT,
        gross=_read_amount(cells[GROSS_PRICE]),
        amount=_read_amount(cells[AMOUNT]),
    )


def _read_rate(cells: Cells) -> RateAmounts:
    printed_rate = cells.get(RATE)
    rate = _expect(parse_rate(printed_rate.text)) if printed_rate else ZERO
    net_sum = _read_amount(cells[NET])
    vat_sum = _read_amount(cells[VAT])
    return RateAmounts(rate, net_sum, vat_sum)


def _read_amount(cell: Block) -> Decimal:
    return _expect(parse_money(cell.text)).amount


def _expect[Number](number: Number | None) -> Number:
    if number is None:
        raise NotUnderstoodError
    return number
