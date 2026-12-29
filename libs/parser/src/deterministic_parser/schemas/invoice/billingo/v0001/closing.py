"""Reads the table and its totals. The sums show whether the columns are what their headers say."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.billingo.v0001 import labels
from deterministic_parser.schemas.invoice.billingo.v0001.amounts import parse_code, parse_rate
from deterministic_parser.schemas.invoice.billingo.v0001.frame import are_different
from deterministic_parser.schemas.invoice.billingo.v0001.items import check_quantity, read_item, understand
from deterministic_parser.schemas.invoice.billingo.v0001.sum_check import Numbers, RateNumbers, find_mismatches
from deterministic_parser.schemas.sums import MISTAKE

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.v0001.items import Item
    from deterministic_parser.schemas.invoice.billingo.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0001.table import Table, Total
    from deterministic_parser.schemas.sums import Mismatch

# The rate or the code at the start of its label.
RATE_NAME = r"^(?:[0-9]+(?:,[0-9]+)? ?%|[^\W\d_]+)(?=\s)"


class Closing(NamedTuple):
    """The rows and the totals, whose amounts are understood."""

    items: Sequence[Item | None]
    numbers: Numbers | None
    mismatches: Sequence[Mismatch]

    @property
    def agrees(self) -> bool:
        """Tells whether every amount is understood, and all of them agree but for a rounding."""
        if self.numbers is None or not self.numbers.has_all_rates:
            return False
        return all(code != MISTAKE for code, _ in self.mismatches)


def is_proven(table: Table, closing: Closing) -> bool:
    """Tells whether the sums prove the columns and totals, so that labels in an unknown language are certain."""
    net, *_, total = table.totals
    # The label of the total is known by its repetition.
    is_same = total.label.text == table.large.label.text
    headers = table.pages[0].header.cells
    are_clear = are_different(headers) and are_different((net.label, total.label))
    # Zero times anything is zero, so rows without a price prove nothing.
    has_price = any(item.numbers.net for item in closing.items if item)
    return closing.agrees and has_price and is_same and are_clear


def split_rate(label: Text) -> tuple[Text | None, Text]:
    """Splits the label of the VAT into the rate or the code, and the words behind it."""
    name = label.search(RATE_NAME)
    return name, label.leave_out(name) if name else label


def understand_closing(table: Table) -> Closing:
    """Understands all amounts and compares them."""
    items = [understand(row, table.money) for row in table.rows]
    numbers = _find_numbers([item for item in items if item], table)
    if numbers is None or None in items:
        return Closing(items, None, ())
    return Closing(items, numbers, list(find_mismatches(numbers, table.money.decimals)))


def read_table(reader: Reader, table: Table, closing: Closing) -> None:
    """Reads the headers and the rows."""
    first, *others = [page.header for page in table.pages]
    if not reader.is_foreign or is_proven(table, closing):
        for cell, label in zip(first.cells, labels.HEADERS, strict=True):
            reader.claim(cell, label)
        for header in others:
            reader.repeat([first], [header])
    for item in filter(None, closing.items):
        read_item(reader.document, item, table.money)
        check_quantity(reader.document, item)


def read_totals(reader: Reader, table: Table, closing: Closing) -> None:
    """Reads the total above the table and the totals below it."""
    net, *rates, total = table.totals
    if reader.is_foreign and not is_proven(table, closing):
        return
    document, money = reader.document, table.money
    if reader.claim(net.label, labels.NET_TOTAL):
        document.data.read("net_total", net.amount, convert=money.parse_total)
    _read_rates(reader, table, closing, rates)
    # If the two amounts differ, the second one stays a leftover.
    if reader.claim(total.label, labels.TOTAL):
        document.fixed_text(total.amount, table.large.amount.text)
    if reader.claim(table.large.label, labels.TOTAL):
        amount = table.large.amount
        document.data.read("total", amount, convert=lambda _: money.amount)
        derive_currency(document, money.symbol, amount.page)
    for mismatch in closing.mismatches:
        document.warn(*mismatch)


def _read_rates(reader: Reader, table: Table, closing: Closing, rates: Sequence[Total]) -> None:
    """Reads one line for each rate and each code of the items, or nothing if one is missing or there is another."""
    if closing.numbers is None:
        return
    if closing.numbers.has_all_rates:
        for rate in rates:
            _read_rate(reader, rate, table)
    elif not rates:
        reader.document.warn("part_missing", "The document does not say how much VAT each rate gives.")


def _read_rate(reader: Reader, line: Total, table: Table) -> None:
    name, words = split_rate(line.label)
    if name is None or not reader.claim(words, labels.RATE_LINE):
        return
    fields = reader.document.data.add_row("vat_rates")
    if fields.read("rate", name, convert=parse_rate) is None:
        fields.read("name", name, convert=parse_code)
    fields.read("vat", line.amount, convert=table.money.parse_total)


def _find_numbers(items: Sequence[Item], table: Table) -> Numbers | None:
    """Collects the numbers, or nothing if one of the totals is not understood."""
    parsed = [table.money.parse_total(total.amount.text) for total in table.totals]
    amounts = [amount for amount in parsed if amount is not None]
    if len(amounts) < len(parsed):
        return None
    net, *vats, _ = amounts
    lines = table.totals[1:-1]
    rates = list(map(_understand_rate, lines, vats, strict=True))
    return Numbers([item.numbers for item in items], net, rates, table.money.amount)


def _understand_rate(line: Total, vat: Decimal) -> RateNumbers:
    name, _ = split_rate(line.label)
    printed = name.text if name else ""
    return RateNumbers(parse_rate(printed), parse_code(printed), vat)
