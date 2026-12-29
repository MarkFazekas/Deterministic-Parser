"""Reads the table and its totals."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.billingo.closing import Closing, collect_numbers, read_headers, read_rates
from deterministic_parser.schemas.invoice.billingo.v0001 import labels
from deterministic_parser.schemas.invoice.billingo.v0001.amounts import parse_code, parse_rate
from deterministic_parser.schemas.invoice.billingo.v0001.items import check_quantity, read_item, understand
from deterministic_parser.schemas.invoice.billingo.v0001.sum_check import find_mismatches

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.billingo.closing import Key
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0001.items import Item
    from deterministic_parser.schemas.invoice.billingo.v0001.table import Table


def understand_closing(table: Table) -> Closing[Item]:
    """Understands all amounts and compares them."""
    money = table.money
    items = [understand(row, money) for row in table.rows]
    rows = [item.numbers for item in items if item]
    # The total is understood already.
    above = table.totals[:-1]
    numbers = collect_numbers(rows, above, money.amount, money.parse_total, _parse_name)
    if numbers is None or None in items or not _has_last_total(table):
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
    """Reads the total above the table and the totals below it."""
    net, *rates, total = table.totals
    if reader.is_foreign and not _is_proven(table, closing):
        return
    document, money = reader.document, table.money
    if reader.claim(net.label, labels.NET_TOTAL):
        document.data.read("net_total", net.amount, convert=money.parse_total)
    read_rates(reader, rates, closing.numbers, labels.RATE_LINE)
    # If the two amounts differ, the second one stays a leftover.
    if reader.claim(total.label, labels.TOTAL):
        document.fixed_text(total.amount, table.large.amount.text)
    if reader.claim(table.large.label, labels.TOTAL):
        amount = table.large.amount
        document.data.read("total", amount, convert=lambda _: money.amount)
        derive_currency(document, money.symbol, amount.page)
    for mismatch in closing.mismatches:
        document.warn(*mismatch)


def _is_proven(table: Table, closing: Closing[Item]) -> bool:
    """Tells whether the sums and the repetition of the total prove what the labels in an unknown language are."""
    net, *_, total = table.totals
    is_same = total.label.text == table.large.label.text
    headers = table.pages[0].header.cells
    return is_same and closing.is_proven(headers, (net.label, total.label))


def _parse_name(text: str) -> Key:
    return parse_rate(text), parse_code(text)


def _has_last_total(table: Table) -> bool:
    """Tells whether the total below the table is understood too."""
    printed = table.totals[-1].amount.text
    return table.money.parse_total(printed) is not None
