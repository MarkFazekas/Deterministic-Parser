"""Checks whether the amounts agree. A contradiction changes no value.

The public charges count towards the amount payable, and not towards the totals of the invoice itself. The last row of the
VAT breakdown is that of these charges, and the rows above it are those of the items.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import (
    PERCENT,
    ZERO,
    TaxedRow,
    check_row,
    compare,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schemas.sums import Mismatch

    Numbers = Mapping[str, Decimal]

DECIMALS = 2
ITEM_COLUMNS = ("quantity", "unit_price", "vat_rate", "net", "vat", "gross")
TOTALS = MappingProxyType({"net": "net amounts", "vat": "VAT amounts", "gross": "gross amounts"})
BREAKDOWN = "the VAT breakdown says"


class Sums(NamedTuple):
    """All numbers of a document."""

    items: Sequence[Numbers]
    rates: Sequence[Numbers]
    amounts: Numbers

    @property
    def has_proof(self) -> bool:
        """Tells whether the numbers can prove what each of them is. Zeros agree with everything."""
        proofs = [item["gross"] for item in self.items]
        proofs.append(self.amounts["public_charges_total"])
        return bool(self.items and self.rates) and all(proofs)


def find_mistakes(sums: Sums) -> Iterator[Mismatch]:
    """Describes everything that does not agree."""
    for place, item in enumerate(sums.items, start=1):
        numbers = [item[column] for column in ITEM_COLUMNS]
        yield from check_row(TaxedRow(*numbers), place, DECIMALS)
    yield from _check_totals(sums)
    yield from _check_rates(sums.items, sums.rates[:-1])
    if sums.rates:
        yield from _check_last_rate(sums.rates[-1], sums.amounts)
    yield from _check_payable(sums.amounts)


def _check_totals(sums: Sums) -> Iterator[Mismatch]:
    amounts = sums.amounts
    for name, words in TOTALS.items():
        added = (f"The {words} of the items add up to", _add(sums.items, name))
        yield from compare(added, ("their total is", amounts[f"{name}_total"]), DECIMALS)
    both = ("The net total and the VAT add up to", amounts["net_total"] + amounts["vat_total"])
    yield from compare(both, ("the gross total is", amounts["gross_total"]), DECIMALS)


def _check_rates(items: Sequence[Numbers], rows: Sequence[Numbers]) -> Iterator[Mismatch]:
    """Compares the items with the rows of each rate. Two codes can have the same rate, such as zero."""
    rates = [item["vat_rate"] for item in items]
    rates += [row["rate"] for row in rows]
    for rate in dict.fromkeys(rates):
        same_items = [item for item in items if item["vat_rate"] == rate]
        same_rows = [row for row in rows if row["rate"] == rate]
        yield from _check_rate(rate, same_items, same_rows)


def _check_rate(rate: Decimal, items: Sequence[Numbers], rows: Sequence[Numbers]) -> Iterator[Mismatch]:
    base = _add(rows, "base")
    net = (f"The net amounts of the items with {rate} % add up to", _add(items, "net"))
    yield from compare(net, (BREAKDOWN, base), DECIMALS)
    vat = (f"The VAT of the items with {rate} % adds up to", _add(items, "vat"))
    printed = _add(rows, "vat")
    if vat[1] != printed:
        # The VAT can also come from the sum of the net amounts. Then only the rounding of each item is between them.
        exact = base * rate * PERCENT
        is_exact = bool(rate) and is_rounding(printed, exact, DECIMALS)
        rounded = 1 + len(items) if is_exact else 0
        yield describe_mismatch(vat, (BREAKDOWN, printed), DECIMALS, rounded)


def _check_last_rate(row: Numbers, amounts: Numbers) -> Iterator[Mismatch]:
    charges = ("The public charges add up to", amounts["public_charges_total"])
    yield from compare(charges, ("the last row of the VAT breakdown says", row["base"]), DECIMALS)
    vat = row["vat"] or row["rate"]
    yield from compare(("The public charges have a VAT of", ZERO), ("their row says", vat), DECIMALS)


def _check_payable(amounts: Numbers) -> Iterator[Mismatch]:
    public = amounts["public_charges_total"]
    charges = amounts["duty"] + amounts["import_vat"] + amounts["waybill_charge"]
    yield from compare(("The public charges add up to", charges), ("their total is", public), DECIMALS)
    both = ("The gross total and the public charges add up to", amounts["gross_total"] + public)
    yield from compare(both, ("the amount payable is", amounts["total"]), DECIMALS)


def _add(rows: Sequence[Numbers], name: str) -> Decimal:
    return sum((row[name] for row in rows), ZERO)
