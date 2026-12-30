"""The numbers of a document, which the sums compare. They are only made if every text in a table is understood."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.office_rows import AGREEMENT, DAY, NET
from deterministic_parser.schemas.invoice.postal_services.v0001.pages import join_lines
from deterministic_parser.schemas.invoice.postal_services.v0001.totals import AMOUNT_COLUMNS
from deterministic_parser.schemas.invoice.postal_services.v0001.totals import NAME as RATE_NAME
from deterministic_parser.schemas.invoice.postal_services.v0001.values import (
    make_amount_parser,
    parse_date,
    parse_number,
    parse_rate,
    parse_whole,
    squash,
)
from deterministic_parser.schemas.sums import ZERO

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
    from datetime import date

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.frame import Cells
    from deterministic_parser.schemas.invoice.postal_services.v0001.items import RawItem
    from deterministic_parser.schemas.invoice.postal_services.v0001.offices import DetailRow, OfficeRow

    # The agreement and the name of a post office, without gaps.
    type Key = tuple[str, str]

PERIOD = ("period_start", "period_end")
OFFICE_AMOUNTS = ("net", "gross", "reduced_net", "reduced_gross")
NUMBER_OF_UNITS = "(?<=/)[0-9.]+"


class Amounts(NamedTuple):
    """The amounts of an item, of a rate or of the total."""

    net: Decimal
    discount: Decimal
    surcharge: Decimal
    vat_base: Decimal
    vat: Decimal
    gross: Decimal

    @property
    def is_reduced(self) -> bool:
        """Tells whether there is a discount or a surcharge."""
        return bool(self.discount or self.surcharge)


class ItemNumbers(NamedTuple):
    """The numbers of an item. The price is for a number of units."""

    amounts: Amounts
    quantity: Decimal
    unit_price: Decimal
    price_quantity: Decimal
    rate: Decimal


class RateNumbers(NamedTuple):
    """The numbers of a row of the totals."""

    rate: Decimal
    amounts: Amounts


class Numbers(NamedTuple):
    """The numbers of the items and the totals."""

    items: Sequence[ItemNumbers]
    rates: Sequence[RateNumbers]
    total: Amounts
    grand_total: Decimal
    decimals: int


class Period(NamedTuple):
    """The first and the last day."""

    start: date
    end: date


class OfficeNumbers(NamedTuple):
    """The numbers of a post office in the first table."""

    key: Key
    name: str
    period: Period
    net: Decimal
    gross: Decimal
    reduced_net: Decimal
    reduced_gross: Decimal


class DetailNumbers(NamedTuple):
    """The days of a post office in the second table."""

    key: Key
    name: str
    days: Sequence[tuple[date, Decimal]]

    @property
    def net(self) -> Decimal:
        """The sum of the days."""
        return sum((amount for _, amount in self.days), ZERO)


def add(rows: Sequence[Amounts]) -> Amounts:
    """Adds up the amounts of some rows."""
    nothing = (ZERO,) * len(Amounts._fields)
    columns = zip(nothing, *rows, strict=True)
    return Amounts(*(sum(column, ZERO) for column in columns))


def understand_amounts(cells: Cells, decimals: int) -> Amounts | None:
    """Understands the amounts of a row, if all have the number of decimals of the document."""
    parse = make_amount_parser(decimals)
    amounts = _keep_whole([parse(cells[name].text) for name in AMOUNT_COLUMNS])
    return Amounts(*amounts) if amounts else None


def _keep_whole[Known](parsed: Iterable[Known | None]) -> Sequence[Known]:
    """Returns the values, or nothing if one of them is not understood."""
    everything = list(parsed)
    known = [each for each in everything if each is not None]
    return known if len(known) == len(everything) else ()


def understand_item(item: RawItem, decimals: int) -> ItemNumbers | None:
    """Understands an item."""
    amounts = understand_amounts(item.numbers, decimals)
    numbers = _keep_whole(
        (
            parse_number(item.numbers["quantity"].text),
            parse_number(item.numbers["unit_price"].text),
            understand_price_quantity(item),
            parse_rate(item.rate.text),
        )
    )
    return ItemNumbers(amounts, *numbers) if numbers and amounts else None


def understand_price_quantity(item: RawItem) -> Decimal | None:
    """Understands for how many units the price is. The line about it must have the unit of the item."""
    if item.price_line is None:
        return Decimal(1)
    number = item.price_line.search(NUMBER_OF_UNITS)
    unit = item.price_line.search("(?<=[0-9] ).+$")
    printed = squash(unit.text) if unit else ""
    if number is None or join_lines(item.unit) != printed:
        return None
    return parse_whole(number.text) or None


def understand_rate(cells: Cells, decimals: int) -> RateNumbers | None:
    """Understands a row of the totals."""
    rate = parse_rate(cells[RATE_NAME].text)
    amounts = understand_amounts(cells, decimals)
    if rate is None or amounts is None:
        return None
    return RateNumbers(rate, amounts)


def understand_office(row: OfficeRow, decimals: int) -> OfficeNumbers | None:
    """Understands a row of the first table of the post offices."""
    parse = make_amount_parser(decimals)
    printed = {name: cell.text for name, cell in row.cells.items()}
    period = _keep_whole([parse_date(printed[name]) for name in PERIOD])
    amounts = _keep_whole([parse(printed[name]) for name in OFFICE_AMOUNTS])
    if not period or not amounts:
        return None
    key = _make_key(row.cells.get(AGREEMENT), row.name)
    name = _print(row.name)
    return OfficeNumbers(key, name, Period(*period), *amounts)


def understand_details(row: DetailRow, decimals: int) -> DetailNumbers | None:
    """Understands the days of a post office."""
    parse = make_amount_parser(decimals)
    printed_days = [cells[DAY].text for cells in row.days]
    printed_amounts = [cells[NET].text for cells in row.days]
    days = _keep_whole(map(parse_date, printed_days))
    amounts = _keep_whole(map(parse, printed_amounts))
    if not days or not amounts:
        return None
    key = _make_key(row.agreement, row.name)
    pairs = zip(days, amounts, strict=True)
    return DetailNumbers(key, _print(row.name), list(pairs))


def _make_key(agreement: Text | None, name: Sequence[Text]) -> Key:
    """Leaves out the gaps, because the name is broken at another place in the other table."""
    return join_lines([agreement] if agreement else []), join_lines(name)


def _print(name: Sequence[Text]) -> str:
    return " ".join(line.text for line in name)
