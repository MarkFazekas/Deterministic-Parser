"""Reads the table and the totals. In an unknown language, the sums show whether the columns are what they seem."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import labels
from deterministic_parser.schemas.invoice.alza.v0001.codes import parse_amount, parse_percent
from deterministic_parser.schemas.invoice.alza.v0001.items import read_item, understand
from deterministic_parser.schemas.invoice.alza.v0001.sum_check import Numbers, check_total, find_mismatches
from deterministic_parser.schemas.invoice.alza.v0001.table import COLUMNS
from deterministic_parser.schemas.sums import MISTAKE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.alza.v0001.items import Item
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.alza.v0001.table import Table
    from deterministic_parser.schemas.invoice.alza.v0001.totals import Amount, Totals
    from deterministic_parser.schemas.sums import Mismatch


class Closing(NamedTuple):
    """The rows and the totals, whose amounts are understood."""

    items: Sequence[Item | None]
    totals: Totals
    numbers: Numbers
    mismatches: Sequence[Mismatch]

    @property
    def is_proof(self) -> bool:
        """Tells whether the amounts of all rows agree. Rows whose amounts are zero prove nothing."""
        codes = [code for code, _ in self.mismatches]
        has_amounts = any(item.vat for item in self.numbers.items)
        return has_amounts and None not in self.items and MISTAKE not in codes


def understand_closing(table: Table, totals: Totals) -> Closing:
    """Understands all amounts and compares them, as far as every row is understood."""
    items = list(map(understand, table.rows))
    numbers = Numbers(
        items=[item.numbers for item in items if item],
        gross=totals.gross.money.amount,
        rounding=totals.rounding.money.amount,
        total=totals.total.money.amount,
        currency=totals.total.money.currency,
        rates=[line.numbers for line in totals.rates],
    )
    find = check_total if None in items else find_mismatches
    return Closing(items, totals, numbers, list(find(numbers)))


def read_closing(reader: Reader, table: Table, closing: Closing) -> None:
    """Reads the headers, the rows, the sums and the VAT summary."""
    if reader.is_foreign and not closing.is_proof:
        return
    _read_headers(reader, table)
    for item in filter(None, closing.items):
        read_item(reader.document, item)
    totals = closing.totals
    _read_amount(reader, "gross_total", totals.gross, labels.GROSS_TOTAL)
    _read_amount(reader, "rounding", totals.rounding, labels.ROUNDING)
    _read_amount(reader, "total", totals.total, labels.TOTAL)
    reader.document.data.derive("currency", closing.numbers.currency)
    _read_summary(reader, closing)
    for mismatch in closing.mismatches:
        reader.document.warn(*mismatch)


def _read_headers(reader: Reader, table: Table) -> None:
    first, *others = table.headers
    for column, label in zip(COLUMNS, labels.HEADERS, strict=True):
        header = first.get(column)
        if header:
            reader.claim(header, label)
            for other in others:
                _repeat_header(reader, header, other.get(column))


def _repeat_header(reader: Reader, header: Text, other: Text | None) -> None:
    if other:
        reader.repeat(header, other)


def _read_amount(reader: Reader, name: str, amount: Amount, label: Label) -> None:
    if reader.claim(amount.label, label):
        reader.document.data.read(name, amount.amount, convert=parse_amount)
        reader.document.fixed_text(amount.currency, amount.currency.text)


def _read_summary(reader: Reader, closing: Closing) -> None:
    totals = closing.totals
    document = reader.document
    if reader.claim(totals.summary, labels.SUMMARY):
        document.fixed_text(totals.summary_currency, totals.summary_currency.text)
    headers = zip(totals.summary_headers, labels.SUMMARY_HEADERS, strict=True)
    claimed = [reader.claim(header, label) for header, label in headers]
    if not all(claimed) or not totals.rates:
        return
    for line in totals.rates:
        fields = document.data.add_row("vat_rates")
        fields.read("rate", line.rate, convert=parse_percent)
        fields.read("net", line.net, convert=parse_amount)
        fields.read("vat", line.vat, convert=parse_amount)
    document.data.derive("vat_rates_without_sign", closing.numbers.has_rates_without_sign)
