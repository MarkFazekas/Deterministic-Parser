"""Reads the table and the sums below it. All amounts are understood first, because the sums prove the columns."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001 import labels
from deterministic_parser.schemas.invoice.billzone.v0001.comment import read_comment
from deterministic_parser.schemas.invoice.billzone.v0001.parsing import (
    parse_amount,
    parse_number,
    parse_rate,
    parse_unit,
)
from deterministic_parser.schemas.invoice.billzone.v0001.sum_check import (
    Amounts,
    ItemNumbers,
    Numbers,
    RateNumbers,
    are_rates_complete,
    find_mismatches,
)
from deterministic_parser.schemas.invoice.billzone.v0001.table import (
    GROSS,
    NET,
    QUANTITY,
    RATE,
    UNIT,
    UNIT_PRICE,
    VAT,
    find_table,
    read_header,
)
from deterministic_parser.schemas.invoice.billzone.v0001.totals import find_totals
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Fields, Text
    from deterministic_parser.schemas.invoice.billzone.v0001.parsing import Rate
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.billzone.v0001.table import Cells, Row, Table
    from deterministic_parser.schemas.invoice.billzone.v0001.totals import Totals

    type Parse = Callable[[str], Decimal | None]

AMOUNTS = (NET, VAT, GROSS)


class Item(NamedTuple):
    """A row whose numbers are understood."""

    row: Row
    numbers: ItemNumbers


def read_table(reader: Reader, bodies: Sequence[Text], start: int) -> None:
    """Reads the table, whose header is a line of the first page, and all below it."""
    table = find_table(bodies, start)
    totals = find_totals(bodies, table.last) if table else None
    if table and totals:
        _read_closing(reader, table, totals)
        read_comment(reader, table.comment)


def _read_closing(reader: Reader, table: Table, totals: Totals) -> None:
    """Reads the headers, the items, the sums and the total."""
    currency = totals.money.currency
    for header in table.headers:
        read_header(reader, header, labels.ITEM_HEADERS, currency)
    read_header(reader, totals.header, labels.RATE_HEADERS, currency)
    items = [_understand(row) for row in table.rows]
    for item in filter(None, items):
        _read_item(reader, item)
    _read_sums(reader, totals)
    numbers = _find_numbers([each.numbers for each in items if each], totals)
    # An item that is not read is a leftover, and the sums say nothing without it.
    if numbers is None or None in items:
        return
    if are_rates_complete(numbers):
        for cells in totals.rates:
            _read_rate(reader, cells, totals.money.parse)
    for mismatch in find_mismatches(numbers, totals.money.decimals):
        reader.document.warn(*mismatch)


def _understand(row: Row) -> Item | None:
    cells = row.cells
    quantity = parse_number(cells[QUANTITY].text)
    unit_price = parse_number(cells[UNIT_PRICE].text)
    rate = parse_rate(cells[RATE].text)
    amounts = _parse_amounts(cells, parse_amount)
    is_clear = parse_unit(cells[UNIT].text) is not None
    if quantity is None or unit_price is None or not is_clear:
        return None
    if rate is None or amounts is None:
        return None
    return Item(row, ItemNumbers(quantity, unit_price, rate, amounts))


def _read_item(reader: Reader, item: Item) -> None:
    row, cells = item.row, item.row.cells
    fields = reader.document.data.add_row("items")
    fields.read("name", *row.names)
    labels.STATUS.warn_about_items(reader.document, row.names)
    fields.read(QUANTITY, cells[QUANTITY], convert=parse_number)
    if not item.numbers.unit_price:
        warn_about_quantity(reader.document, cells[QUANTITY])
    fields.read(UNIT, cells[UNIT])
    labels.STATUS.warn_about_sentences(reader.document, [cells[UNIT]])
    fields.read(UNIT_PRICE, cells[UNIT_PRICE], convert=parse_number)
    _read_percentage(fields, "vat", cells[RATE], item.numbers.rate)
    for name in AMOUNTS:
        fields.read(name, cells[name], convert=parse_amount)


def _read_rate(reader: Reader, cells: Cells, parse: Parse) -> None:
    rate = parse_rate(cells[RATE].text)
    if rate is None:
        return
    fields = reader.document.data.add_row("vat_rates")
    _read_percentage(fields, "", cells[RATE], rate)
    for name in AMOUNTS:
        fields.read(name, cells[name], convert=parse)


def _read_percentage(fields: Fields, prefix: str, cell: Text, rate: Rate) -> None:
    """Reads a rate together with the code behind it."""
    start = f"{prefix}_" if prefix else ""
    fields.read(f"{start}rate", cell, convert=lambda _: rate.percentage)
    if rate.code:
        fields.derive(f"{start}code", rate.code)


def _read_sums(reader: Reader, totals: Totals) -> None:
    fields = reader.document.data
    money = totals.money
    if reader.claim(totals.label, labels.SUMS):
        for name, cell in totals.sums.items():
            fields.read(f"{name}_total", cell, convert=money.parse)
    if reader.claim(totals.total_label, labels.TOTAL):
        fields.read("total", totals.total, convert=lambda _: money.amount)
        fields.derive("currency", money.currency)


def _find_numbers(items: list[ItemNumbers], totals: Totals) -> Numbers | None:
    parse = totals.money.parse
    sums = _parse_amounts(totals.sums, parse)
    rates = []
    for cells in totals.rates:
        rate = parse_rate(cells[RATE].text)
        amounts = _parse_amounts(cells, parse)
        if rate is None or amounts is None:
            return None
        rates.append(RateNumbers(rate, amounts))
    return Numbers(items, rates, sums, totals.money.amount) if sums else None


def _parse_amounts(cells: Cells, parse: Parse) -> Amounts | None:
    texts = [cells[name].text for name in AMOUNTS]
    net, vat, gross = map(parse, texts)
    if net is None or vat is None or gross is None:
        return None
    return Amounts(net, vat, gross)
