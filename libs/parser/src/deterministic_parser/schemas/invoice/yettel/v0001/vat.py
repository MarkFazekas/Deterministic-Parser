"""Calculates the VAT in the way of the program, which rounds it once for each rate of a phone number."""

from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schemas.invoice.yettel.v0001.records import ItemRecord, Phone, TaxGroup

ZERO = Decimal(0)
CENT = Decimal("0.01")
PERCENT = Decimal(100)


def add_by_tax(items: Sequence[ItemRecord]) -> Mapping[TaxGroup, Decimal]:
    """Adds up the net amounts of the items with the same rate and classification."""
    bases: dict[TaxGroup, Decimal] = {}
    for item in items:
        before = bases.get(item.tax, ZERO)
        bases[item.tax] = before + item.amounts.net
    return bases


def get_vat(net: Decimal, tax: TaxGroup) -> Decimal:
    """Calculates the VAT of a net amount."""
    return (net * tax.rate / PERCENT).quantize(CENT, ROUND_HALF_UP)


def add_vats(tax: TaxGroup, phones: Sequence[Phone]) -> Decimal:
    """Adds up what the phone numbers pay for a rate. The base of the summary is compared with theirs elsewhere."""
    bases = [add_by_tax(phone.items) for phone in phones]
    vats = [get_vat(nets.get(tax, ZERO), tax) for nets in bases]
    return sum(vats, ZERO)
