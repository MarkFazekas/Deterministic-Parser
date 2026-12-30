"""What the schema has read, for the checks of the sums."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Fields, Text


class Amounts(NamedTuple):
    """The three amounts of a row."""

    net: Decimal
    vat: Decimal
    gross: Decimal


class TaxGroup(NamedTuple):
    """The rate and the classification that items share, and so their row in the VAT summary."""

    rate: Decimal
    classification: str


class Quantity(NamedTuple):
    """How many units there are. If the price is that of a month, they are days of it."""

    number: Decimal
    month_days: int | None = None


class ItemRecord(NamedTuple):
    """An item."""

    line: Text
    quantity: Quantity
    unit_price: Decimal
    tax: TaxGroup
    amounts: Amounts


class Advance(NamedTuple):
    """What is left of an advance. It has no classification."""

    tax: TaxGroup
    amounts: Amounts


class Phone(NamedTuple):
    """A phone number with its fields, its items and its sums."""

    fields: Fields
    number: str
    # Where the items end.
    page: int
    items: Sequence[ItemRecord]
    items_total: Amounts
    telecom: Amounts
    changes: Sequence[Amounts]
    fees: Amounts
    advances: Sequence[Advance]


class RateRecord(NamedTuple):
    """A row of the VAT summary."""

    line: Text
    tax: TaxGroup
    net: Decimal
    vat: Decimal


class Bill(NamedTuple):
    """The amounts of the first page."""

    total: Decimal
    amounts: Amounts
    changes: Sequence[Amounts]
    payable: Amounts


class Balance(NamedTuple):
    """The amounts of the settlement."""

    previous: Decimal
    payments: Sequence[Decimal]
    remaining: Decimal
    current: Decimal
    closing: Decimal
    page: int


def add_up(amounts: Sequence[Amounts]) -> Amounts:
    """Adds up each of the three amounts."""
    zero = Decimal(0)
    return Amounts(
        sum((row.net for row in amounts), zero),
        sum((row.vat for row in amounts), zero),
        sum((row.gross for row in amounts), zero),
    )
