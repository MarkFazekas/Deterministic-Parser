"""Reads the table and its totals."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.billingo.closing import Closing, collect_numbers, read_headers, read_rates
from deterministic_parser.schemas.invoice.billingo.v0002 import labels
from deterministic_parser.schemas.invoice.billingo.v0002.amounts import parse_code, parse_rate
from deterministic_parser.schemas.invoice.billingo.v0002.items import check_quantity, read_item, understand
from deterministic_parser.schemas.invoice.billingo.v0002.sum_check import find_mismatches

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.billingo.closing import Key
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0002.items import Item
    from deterministic_parser.schemas.invoice.billingo.v0002.table import Table


def understand_closing(table: Table) -> Closing[Item]:
    """Understands all amounts and compares them."""
    money = table.money
    items = [understand(row, money) for row in table.rows]
    rows = [item.numbers for item in items if item]
    # The total is understood already.
    above = table.totals[:-1]
    numbers = collect_numbers(rows, above, money.amount, money.parse_total, _parse_name)
    if numbers is None or None in items:
        return Closing(items, None, ())
    return Closing(items, numbers, list(find_mismatches(numbers, money.decimals)))


def read_table(reader: Reader, table: Table, closing: Closing[Item]) -> None:
    """Reads the headers and the rows."""
    if not reader.is_foreign or _is_proven(table, closing):
        read_headers(reader, [page.header for page in table.pages], labels.HEADERS)
    for item in filter(None, closing.items):
        read_item(reader.document, item, table.money)
        check_quantity(reader.document, item)


def read_totals(reader: Reader, table: Table, closing: Closing[Item]) -> None:
    """Reads the totals below the table."""
    net, *rates, total = table.totals
    if reader.is_foreign and not _is_proven(table, closing):
        return
    document, money = reader.document, table.money
    if reader.claim(net.label, labels.NET_TOTAL):
        document.data.read("net_total", net.amount, convert=money.parse_total)
    read_rates(reader, rates, closing.numbers, labels.RATE_LINE)
    if reader.claim(total.label, labels.TOTAL):
        amount = total.amount
        parts = (amount, table.currency)
        document.data.read("total", *parts, convert=lambda _: money.amount)
        derive_currency(document, money.symbol, amount.page)
    for mismatch in closing.mismatches:
        document.warn(*mismatch)


def _is_proven(table: Table, closing: Closing[Item]) -> bool:
    """Tells whether the sums prove what the labels in an unknown language are."""
    net, *_, total = table.totals
    headers = table.pages[0].header.cells
    return closing.is_proven(headers, (net.label, total.label))


def _parse_name(text: str) -> Key:
    return parse_rate(text), parse_code(text)
