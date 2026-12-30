"""The items of made phone bills, and the amounts that follow from them in the way of the layout Yettel.

The amounts of an item are cut off, and the VAT of a sum is rounded.
"""

from collections import defaultdict
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable

Lines = tuple[str, ...]

CENT = Decimal("0.01")
PERCENT = 100
NOTHING = Decimal(0)


class Amounts(NamedTuple):
    """Net, VAT and gross."""

    net: Decimal
    vat: Decimal
    gross: Decimal


ZERO = Amounts(NOTHING, NOTHING, NOTHING)


class MadeItem(NamedTuple):
    """An item, whose amounts follow from the quantity and the price."""

    names: Lines
    quantity: str
    unit: str
    price: str
    rate: str = "20"
    # The classification, which stands above the first of the items that share it.
    code: str = "CPA 00.41.10"
    calls: str = ""
    period: str = "02.01. - 02.28."

    @property
    def amounts(self) -> Amounts:
        """The three amounts, of which the gross one is calculated first."""
        days, _, month = self.quantity.partition("/")
        quantity = parse_number(days) / Decimal(month or 1)
        rate = Decimal(self.rate)
        with_vat = PERCENT + rate
        price = quantity * parse_number(self.price)
        gross = (price * with_vat / PERCENT).quantize(CENT, ROUND_DOWN)
        vat = (gross * rate / with_vat).quantize(CENT, ROUND_DOWN)
        return Amounts(gross - vat, vat, gross)


class MadeGroup(NamedTuple):
    """A group with its items."""

    name: str
    items: tuple[MadeItem, ...] = ()


class MadePhone(NamedTuple):
    """A phone number with its fees, and maybe an advance that is used up."""

    number: str
    groups: tuple[MadeGroup, ...]
    advance: Amounts = ZERO

    @property
    def items(self) -> list[MadeItem]:
        """The items of all groups."""
        return [item for group in self.groups for item in group.items]

    @property
    def items_total(self) -> Amounts:
        """The sum of the items."""
        return add_up(item.amounts for item in self.items)

    @property
    def telecom(self) -> Amounts:
        """The fees of the services, with the VAT of each rate rounded once."""
        rates = list_rates([self])
        net = sum((rate.net for rate in rates), NOTHING)
        vat = sum((rate.vat for rate in rates), NOTHING)
        return Amounts(net, vat, net + vat)

    @property
    def fees(self) -> Amounts:
        """The fees without the advance that is used up."""
        return add_up([self.telecom, self.advance])


class MadeRate(NamedTuple):
    """A row of the VAT summary."""

    rate: str
    code: str
    net: Decimal
    vat: Decimal


def parse_number(number: str) -> Decimal:
    """Understands a printed number."""
    return Decimal(number.replace(",", "."))


def add_up(amounts: Iterable[Amounts]) -> Amounts:
    """Adds up each of the three amounts."""
    columns = zip(ZERO, *amounts, strict=True)
    return Amounts(*(sum(column, NOTHING) for column in columns))


def list_rates(phones: Iterable[MadePhone]) -> list[MadeRate]:
    """Adds up the net amounts for each rate and classification, and rounds the VAT of each sum."""
    nets: defaultdict[tuple[str, str], Decimal] = defaultdict(Decimal)
    for phone in phones:
        for item in phone.items:
            nets[item.rate, item.code] += item.amounts.net
    return [_make_rate(*key, net) for key, net in nets.items()]


def _make_rate(rate: str, code: str, net: Decimal) -> MadeRate:
    vat = net * Decimal(rate) / PERCENT
    return MadeRate(rate, code, net, vat.quantize(CENT, ROUND_HALF_UP))


def plain(amount: Decimal) -> str:
    """Prints an amount of the appendix."""
    return f"{amount:.2f}".replace(".", ",")


def grouped(amount: Decimal) -> str:
    """Prints an amount of the first page."""
    return f"{amount:,.2f}".replace(",", " ").replace(".", ",")


SIGNAL = MadeItem(("Lantern signal for a small", "harbour 25 GB"), "07/28", "day", "8130,00")
FOG_HORN = MadeItem(("Fog horn",), "1", "month", "615,75")
TIDE_CHART = MadeItem(("Tide chart",), "2,00", "pcs", "95,85", "8", "CPA 00.41.25", "14")
PHONES = (
    MadePhone(
        "00-000-0731",
        (MadeGroup("Every month", (SIGNAL, FOG_HORN)), MadeGroup("Per call", (TIDE_CHART,))),
    ),
    MadePhone(
        "00-000-0732",
        (MadeGroup("Every month", (FOG_HORN._replace(price="487,30"),)), MadeGroup("Per call")),
    ),
)
