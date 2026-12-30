"""Reads everything with an amount: the items, the VAT rates and the totals."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.innvoice.v0001.labels import (
    COLUMNS,
    PAYABLE,
    STATUS,
    SUMMARY_COLUMNS,
    TOTAL,
    has_clear_label,
)
from deterministic_parser.schemas.invoice.innvoice.v0001.mistakes import Numbers, Sums, find_mistakes
from deterministic_parser.schemas.invoice.innvoice.v0001.values import (
    Rate,
    parse_number,
    parse_rate,
    parse_total,
    parse_unit_price,
)
from deterministic_parser.schemas.sums import TaxedRow
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Fields, Text
    from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.innvoice.v0001.table import Amounts, Body, Row, Summary
    from deterministic_parser.schemas.invoice.innvoice.v0001.values import Money

    Parse = Callable[[str], Decimal | None]
    Items = Sequence["ReadItem | None"]
    Rates = Sequence["ReadRate | None"]

# The fields of the three last amounts of each row.
SUMS = ("net", "vat", "gross")
# Such as "pcs". A number in it is a text of its own, and so is a second label.
UNIT = r"^[^\W\d_](?:(?! [0-9])[^:])*$"
# In which the total in words is printed, such as "one hundred seventy-eight 64/100".
WORDS = r"^[^\W\d_][^0-9:]*(?: [0-9]{2}/100)?$"


class ReadItem(NamedTuple):
    """An item whose numbers are all understood."""

    row: Row
    rate: Rate
    numbers: TaxedRow


class ReadRate(NamedTuple):
    """A row of the summary whose amounts are all understood."""

    row: Amounts
    rate: Rate
    sums: Sums


def read_amounts(claims: Claims, body: Body, names: dict[str, str]) -> bool:
    """Reads the items and the summary, and tells whether the summary is read.

    `names` says what the codes of the VAT rates stand for. In an unknown language, only the amounts prove what the
    columns and the rows are. So nothing is read unless all of them agree, and at least one of them is not zero.
    """
    summary = body.summary
    money = parse_total(summary.amount.text) if summary else None
    if summary is None or money is None:
        return False
    items = [_understand_item(row, money) for row in body.rows]
    rates = [_understand_rate(row, money) for row in summary.rates]
    numbers = None if body.has_unread_line else _collect(items, rates, summary, money)
    if not _check(claims, numbers, summary.payable.page):
        return False
    _warn_about_headers(claims, body)
    are_headers_known = [claims.label_all(header, COLUMNS) for header in body.headers]
    if all(are_headers_known):
        for item in filter(None, items):
            _read_item(claims, item, money)
    if claims.label_all(summary.header, SUMMARY_COLUMNS):
        for rate in filter(None, rates):
            _read_rate(claims, rate, money, names)
    _read_totals(claims, summary, money)
    return True


def _warn_about_headers(claims: Claims, body: Body) -> None:
    """Warns about each page with items but no header, because a row can be lost together with it."""
    for page in body.pages_without_header:
        message = f"The table on page {page} has no header, so a part of the page may be missing."
        claims.document.warn("part_missing", message, page)


def _check(claims: Claims, numbers: Numbers | None, page: int) -> bool:
    """Warns about mistakes, and tells whether the amounts can be read. Without all numbers, there is no check."""
    mistakes = list(find_mistakes(numbers)) if numbers else []
    if claims.is_foreign:
        return numbers is not None and numbers.has_proof and not mistakes
    for mistake in mistakes:
        claims.document.warn(*mistake, page)
    return True


def _understand_item(row: Row, money: Money) -> ReadItem | None:
    """Understands an item, or nothing if one of its values does not have its form."""
    cells = row.cells
    quantity = parse_number(cells.quantity.text)
    unit_price = parse_unit_price(cells.unit_price.text)
    rate = parse_rate(cells.vat_rate.text)
    sums = _understand_sums(cells.sums, money.parse)
    if quantity is None or unit_price is None:
        return None
    if rate is None or sums is None:
        return None
    return ReadItem(row, rate, TaxedRow(quantity, unit_price, rate.rate, *sums))


def _understand_rate(row: Amounts, money: Money) -> ReadRate | None:
    rate = parse_rate(row.name.text)
    sums = _understand_sums(row[1:], money.parse_with_symbol)
    return ReadRate(row, rate, sums) if rate and sums else None


def _understand_sums(cells: Sequence[Text], parse: Parse) -> Sums | None:
    net, vat, gross = (parse(cell.text) for cell in cells)
    if net is None or vat is None or gross is None:
        return None
    return Sums(net, vat, gross)


def _collect(items: Items, rates: Rates, summary: Summary, money: Money) -> Numbers | None:
    """Collects all numbers, if every one is understood. Otherwise, the sums say nothing."""
    totals = _understand_sums(summary.total[1:], money.parse_with_symbol)
    if totals is None or None in items or None in rates:
        return None
    return Numbers(
        items=[(item.rate, item.numbers) for item in items if item],
        rates=[(rate.rate, rate.sums) for rate in rates if rate],
        totals=totals,
        payable=money.amount,
        decimals=money.decimals,
    )


def _read_item(claims: Claims, item: ReadItem, money: Money) -> None:
    """Reads an item, unless its texts have a label of another part of the layout."""
    document, row = claims.document, item.row
    if any(map(has_clear_label, row.lines)):
        return
    fields = document.data.add_row("items")
    fields.read("name", *row.names)
    STATUS.warn_about_items(document, row.names[:1])
    # An item can be a deposit or a sample, but such a word on a line of its own below it is a stamp.
    STATUS.warn_about_lines(document, row.names[1:])
    fields.read("note", *row.notes)
    for note in row.notes:
        claims.warn_about_state(note)
    _read_quantity(document, fields, item)
    _read_vat_rate(fields, row.cells.vat_rate, item.rate, "vat_")
    _read_sums(fields, row.cells.sums, money.parse)


def _read_quantity(document: Document, fields: Fields, item: ReadItem) -> None:
    cells = item.row.cells
    fields.read("quantity", cells.quantity, convert=parse_number)
    fields.read("unit", cells.unit, convert=_parse_unit)
    STATUS.warn_about_sentences(document, [cells.unit])
    fields.read("unit_price", cells.unit_price, convert=parse_unit_price)
    if not item.numbers.product:
        warn_about_quantity(document, cells.quantity)
        warn_about_quantity(document, cells.unit_price)


def _parse_unit(text: str) -> str | None:
    return text if re.search(UNIT, text) else None


def _read_rate(claims: Claims, read: ReadRate, money: Money, names: dict[str, str]) -> None:
    fields = claims.document.data.add_row("vat_rates")
    _read_vat_rate(fields, read.row.name, read.rate, "")
    name = names.get(read.rate.code or "")
    if name:
        fields.derive("name", name)
    _read_sums(fields, read.row[1:], money.parse_with_symbol)


def _read_vat_rate(fields: Fields, printed: Text, rate: Rate, prefix: str) -> None:
    fields.read(f"{prefix}rate", printed, convert=lambda _: rate.rate)
    if rate.code:
        fields.derive(f"{prefix}code", rate.code)


def _read_sums(fields: Fields, cells: Sequence[Text], parse: Parse, suffix: str = "") -> None:
    """Reads a net amount, its VAT and the gross amount."""
    for name, cell in zip(SUMS, cells, strict=True):
        fields.read(f"{name}{suffix}", cell, convert=parse)


def _read_totals(claims: Claims, summary: Summary, money: Money) -> None:
    fields = claims.document.data
    if claims.label(summary.total.name, TOTAL):
        _read_sums(fields, summary.total[1:], money.parse_with_symbol, "_total")
    if claims.label(summary.payable, PAYABLE):
        fields.read("total", summary.amount, convert=lambda _: money.amount)
        derive_currency(claims.document, money.symbol, summary.payable.page)
        words = summary.words
        # Every document has it, at a place where nothing else stands, so an unknown language needs no warning.
        if words and words.search(WORDS):
            fields.read("total_in_words", words)
            STATUS.warn_about_sentences(claims.document, [words])
