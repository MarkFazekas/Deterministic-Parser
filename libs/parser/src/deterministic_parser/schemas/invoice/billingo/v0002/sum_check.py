"""Checks whether the numbers of a document agree. A contradiction changes no value.

The seller chooses whether the amounts of the rows are rounded to whole forints or to two decimals, and the document does
not say which. If no row has decimals, they are whole. Each total is rounded on its own, so the totals of a correct
document can miss each other by one, which is a `rounding_difference`. A total that is not the sum of its rows is a
mistake.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.v0002.amounts import ROW_DECIMALS
from deterministic_parser.schemas.sums import (
    ZERO,
    count_decimals,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.invoice.billingo.closing import ItemNumbers, Numbers
    from deterministic_parser.schemas.sums import Mismatch


def find_mismatches(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    rows = _count_row_decimals(numbers.items, decimals)
    for number, item in enumerate(numbers.items, start=1):
        yield from _check_row(item, number, rows)
    net = _add(row.net for row in numbers.items)
    if not is_rounding(net, numbers.net, decimals):
        added = ("The net prices of the items add up to", net)
        yield describe_mismatch(added, ("the net total is", numbers.net), decimals)
    gross = _add(row.gross for row in numbers.items)
    exact = [net + vat for vat in _add_vats(numbers.items)]
    if not _agrees(numbers.total, (gross, *exact), decimals):
        added = ("The gross prices of the items add up to", gross)
        yield describe_mismatch(added, ("the total is", numbers.total), decimals)
    if numbers.has_all_rates:
        yield from _check_rates(numbers, decimals)
        yield from _check_total(numbers, decimals)


def _check_row(row: ItemNumbers, number: int, decimals: int) -> Iterator[Mismatch]:
    """Describes what does not agree in the row with this number, whose amounts are rounded to some decimals."""
    product = row.quantity * row.unit_price
    # The unit price is printed with all its decimals, so only the net price is rounded, whatever the quantity is.
    if not is_rounding(product, row.net, decimals):
        price = (f"The unit price of item {number} times its quantity is", product)
        yield describe_mismatch(price, ("its net price is", row.net), decimals)
    first, second = _find_exact_vats(row)
    net = row.net
    exact = (net + first, net + second, product + second)
    if not _agrees(row.gross, exact, decimals):
        both = (f"The net price and the VAT of item {number} are", exact[0])
        yield describe_mismatch(both, ("its gross price is", row.gross), decimals)


def _count_row_decimals(items: Sequence[ItemNumbers], decimals: int) -> int:
    """Tells to how many decimals the rows are rounded, if the totals have some. A zero at the end is not printed."""
    amounts = [amount for row in items for amount in (row.net, row.gross)]
    are_whole = decimals == 0 and not any(map(count_decimals, amounts))
    return 0 if are_whole else ROW_DECIMALS


def _find_exact_vats(row: ItemNumbers) -> tuple[Decimal, Decimal]:
    """Finds the VAT before it is rounded, of the printed net price and of the exact one. Either can be the right one."""
    exact = row.quantity * row.unit_price
    return row.net * row.factor, exact * row.factor


def _check_rates(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    for line in numbers.rates:
        rows = [row for row in numbers.items if row.key == line.key]
        printed = _add(row.gross - row.net for row in rows)
        if not _agrees(line.vat, (printed, *_add_vats(rows)), decimals):
            added = (f"The VAT of the items with {line.name} adds up to", printed)
            yield describe_mismatch(added, ("its total is", line.vat), decimals)


def _check_total(numbers: Numbers, decimals: int) -> Iterator[Mismatch]:
    """Compares the totals with each other. A total of zero is not rounded, such as the VAT of an exemption."""
    parts = [numbers.net, *(line.vat for line in numbers.rates)]
    both = _add(parts)
    if both != numbers.total:
        rounded = [amount for amount in (*parts, numbers.total) if amount]
        added = ("The net total and the VAT add up to", both)
        yield describe_mismatch(added, ("the total is", numbers.total), decimals, len(rounded))


def _add_vats(rows: Sequence[ItemNumbers]) -> tuple[Decimal, Decimal]:
    """Adds up the VAT of the printed net prices, and that of the exact ones."""
    vats = [_find_exact_vats(row) for row in rows]
    printed = _add(first for first, _ in vats)
    return printed, _add(second for _, second in vats)


def _agrees(printed: Decimal, candidates: Iterable[Decimal], decimals: int) -> bool:
    return any(is_rounding(printed, exact, decimals) for exact in candidates)


def _add(amounts: Iterable[Decimal]) -> Decimal:
    return sum(amounts, ZERO)
