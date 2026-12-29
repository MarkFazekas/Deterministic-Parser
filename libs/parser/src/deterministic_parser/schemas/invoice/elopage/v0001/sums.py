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
from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, compare, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
    from deterministic_parser.schemas.invoice.elopage.v0001.rows import Cells
    from deterministic_parser.schemas.invoice.elopage.v0001.table import Row
    from deterministic_parser.schemas.invoice.elopage.v0001.totals import Totals
    from deterministic_parser.schemas.sums import Mismatch


class NotUnderstoodError(ValueError):
    """An amount is not clear, so nothing can be checked."""


class RowAmounts(NamedTuple):
    """The numbers of a row."""

    quantity: Decimal
    net: Money
    factor: Decimal
    gross: Decimal
    amount: Decimal

    def find_mistakes(self, number: int, decimals: int) -> Iterator[Mismatch]:
        """Describes what does not agree in the row with this number."""
        half = HALF.scaleb(-decimals)
        exact = self.net.amount * self.factor
        # The net price may be rounded too, at its last decimal.
        last_digit = Decimal(1).scaleb(-self.net.decimals)
        doubt = last_digit * HALF * self.factor
        if abs(exact - self.gross) > half + doubt:
            with_vat = (f"The net price of row {number} with the VAT is", exact)
            yield describe_mismatch(with_vat, ("its gross price is", self.gross), decimals)
        from_gross = abs(self.gross * self.quantity - self.amount)
        from_net = abs(exact * self.quantity - self.amount)
        largest = half + doubt * abs(self.quantity)
        if from_gross > half and from_net > largest:
            product = (f"The gross price of row {number} times its quantity is", self.gross * self.quantity)
            yield describe_mismatch(product, ("its amount is", self.amount), decimals)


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


def find_mistakes(rows: Sequence[Row], totals: Totals) -> list[Mismatch] | None:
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


def _check_rows(sums: Sums) -> Iterator[Mismatch]:
    for number, row in enumerate(sums.rows, start=1):
        yield from row.find_mistakes(number, sums.total.unit)


def _check_totals(sums: Sums) -> Iterator[Mismatch]:
    decimals = sums.total.unit
    total = ("the total is", sums.total.amount)
    rows = ("The rows add up to", sum((row.amount for row in sums.rows), ZERO))
    yield from compare(rows, total, decimals)
    with_vat = sums.both.net + sums.both.vat
    yield from compare(("The net sum and the VAT add up to", with_vat), total, decimals)
    net_sum = sum((row.net for row in sums.rates), ZERO)
    net = ("The net sums of the VAT rates add up to", net_sum)
    yield from compare(net, ("their total is", sums.both.net), decimals)
    vat = ("The VAT of the VAT rates adds up to", sum((row.vat for row in sums.rates), ZERO))
    yield from compare(vat, ("its total is", sums.both.vat), decimals)
    yield from _check_rates(sums)


def _check_rates(sums: Sums) -> Iterator[Mismatch]:
    # Each row can be rounded before the VAT is added up.
    tolerance = _get_unit(sums) * (len(sums.rows) + 1)
    for row in sums.rates:
        exact = row.net * row.rate * PERCENT
        if abs(exact - row.vat) > tolerance:
            part = (f"{row.rate} % of the net sum is", exact)
            yield describe_mismatch(part, ("its VAT is", row.vat), sums.total.unit)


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
