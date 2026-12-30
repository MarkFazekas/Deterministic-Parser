"""Reads everything with an amount: the items, the totals of the VAT rates and those of the invoice."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.tensoft.v0001.boxes import split_field
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import (
    COLUMNS,
    IDENTIFIER,
    PAYABLE,
    RATE_TOTAL,
    STATUS,
    TOTALS,
)
from deterministic_parser.schemas.invoice.tensoft.v0001.sum_check import Numbers, Sums, find_mistakes
from deterministic_parser.schemas.invoice.tensoft.v0001.values import (
    parse_amount,
    parse_code,
    parse_money,
    parse_number,
    parse_rate,
    parse_unit,
)
from deterministic_parser.schemas.sums import TaxedRow
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Fields, Text
    from deterministic_parser.schemas.invoice.tensoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import Amounts, Sheet
    from deterministic_parser.schemas.invoice.tensoft.v0001.table import Body, Closing, RateRow, Row
    from deterministic_parser.schemas.invoice.tensoft.v0001.values import Money

    type ReadItems = Sequence["ReadItem | None"]
    type ReadRates = Sequence["ReadRate | None"]

TOTAL_NAMES = ("net_total", "vat_total", "gross_total")


class ReadItem(NamedTuple):
    """An item whose numbers are all understood."""

    row: Row
    numbers: TaxedRow


class ReadRate(NamedTuple):
    """A row with the total of a rate, whose numbers are all understood."""

    row: RateRow
    rate: Decimal
    sums: Sums


def read_amounts(claims: Claims, sheets: Sequence[Sheet], body: Body) -> bool:
    """Reads the items and the totals, and tells whether the totals are read.

    In an unknown language, only the amounts prove what the columns and the rows are. So nothing is read unless all of
    them agree, and at least one of them is not zero.
    """
    closing = body.closing
    money = parse_money(closing.payable.amount.text) if closing else None
    if closing is None or money is None:
        # Nothing tells the currency, and a page may be missing.
        return False
    items = list(map(_understand_item, body.rows))
    rates = list(map(_understand_rate, closing.rates))
    numbers = None if body.has_unread_line else _collect(items, rates, closing, money)
    if not _check(claims, numbers, closing):
        return False
    are_known = [claims.label_all(sheet.header, COLUMNS) for sheet in sheets]
    if all(are_known):
        for item in filter(None, items):
            _read_item(claims, item)
    for rate in filter(None, rates):
        _read_rate(claims, rate)
    _read_totals(claims, closing, money)
    return True


def _check(claims: Claims, numbers: Numbers | None, closing: Closing) -> bool:
    """Warns about mistakes, and tells whether the amounts can be read. Without all numbers, there is no check."""
    if numbers is None:
        return not claims.is_foreign
    mistakes = list(find_mistakes(numbers))
    if claims.is_foreign:
        return numbers.has_proof and not mistakes
    for mistake in mistakes:
        claims.document.warn(*mistake, closing.payable.label.page)
    return True


def _understand_item(row: Row) -> ReadItem | None:
    """Understands an item, or nothing if one of its numbers does not have its form."""
    printed = row.numbers
    quantity = parse_number(printed.quantity.text)
    unit_price = parse_number(printed.unit_price.text)
    rate = parse_rate(printed.amounts.rate.text)
    sums = _understand_sums(printed.amounts)
    if quantity is None or unit_price is None:
        return None
    if rate is None or sums is None:
        return None
    return ReadItem(row, TaxedRow(quantity, unit_price, rate, *sums))


def _understand_rate(row: RateRow) -> ReadRate | None:
    rate = parse_rate(row.amounts.rate.text)
    sums = _understand_sums(row.amounts)
    if rate is None or sums is None:
        return None
    return ReadRate(row, rate, sums)


def _understand_sums(printed: Amounts) -> Sums | None:
    return _parse_sums((printed.net, printed.vat, printed.gross))


def _parse_sums(printed: Sequence[Text]) -> Sums | None:
    net, vat, gross = (parse_amount(text.text) for text in printed)
    if net is None or vat is None or gross is None:
        return None
    return Sums(net, vat, gross)


def _collect(items: ReadItems, rates: ReadRates, closing: Closing, money: Money) -> Numbers | None:
    """Collects all numbers, if every one is understood. Otherwise, the sums say nothing."""
    totals = _parse_sums([total.amount for total in closing.totals])
    if totals is None or None in items or None in rates:
        return None
    return Numbers(
        items=[item.numbers for item in items if item],
        rates=[(rate.rate, rate.sums) for rate in rates if rate],
        totals=totals,
        payable=money.amount,
    )


def _read_item(claims: Claims, item: ReadItem) -> None:
    document, row = claims.document, item.row
    fields = document.data.add_row("items")
    fields.read("name", *row.names)
    # On a line of its own below the name, also a word such as "paid" is a stamp.
    STATUS.warn_about_items(document, row.names[:1])
    STATUS.warn_about_lines(document, row.names[1:])
    _read_identifier(claims, fields, row.identifier)
    _read_quantity(document, fields, item)
    _read_amounts(fields, row.numbers.amounts, "vat_rate")


def _read_identifier(claims: Claims, fields: Fields, lines: Sequence[Text]) -> None:
    """Reads the identifier behind its label. Either can end a line, and a long one is broken inside."""
    if not lines:
        return
    label, first = split_field(lines[0])
    parts = (*first, *lines[1:])
    printed = "".join(part.text for part in parts)
    if parse_code(printed) and claims.label(label, IDENTIFIER):
        fields.read("identifier", *parts, convert=parse_code)


def _read_quantity(document: Document, fields: Fields, item: ReadItem) -> None:
    printed = item.row.numbers
    fields.read("quantity", printed.quantity, convert=parse_number)
    fields.read("unit", *item.row.units, convert=parse_unit)
    STATUS.warn_about_sentences(document, item.row.units)
    fields.read("unit_price", printed.unit_price, convert=parse_number)
    if not item.numbers.product:
        warn_about_quantity(document, printed.quantity)
        warn_about_quantity(document, printed.unit_price)


def _read_rate(claims: Claims, rate: ReadRate) -> None:
    if claims.label(rate.row.label, RATE_TOTAL):
        fields = claims.document.data.add_row("vat_rates")
        _read_amounts(fields, rate.row.amounts, "rate")


def _read_amounts(fields: Fields, printed: Amounts, rate_name: str) -> None:
    fields.read("net", printed.net, convert=parse_amount)
    fields.read(rate_name, printed.rate, convert=parse_rate)
    fields.read("vat", printed.vat, convert=parse_amount)
    fields.read("gross", printed.gross, convert=parse_amount)


def _read_totals(claims: Claims, closing: Closing, money: Money) -> None:
    fields = claims.document.data
    for name, total, label in zip(TOTAL_NAMES, closing.totals, TOTALS, strict=True):
        if claims.label(total.label, label):
            fields.read(name, total.amount, convert=parse_amount)
    payable = closing.payable
    if claims.label(payable.label, PAYABLE):
        fields.read("total", payable.amount, convert=lambda _: money.amount)
        derive_currency(claims.document, money.symbol, payable.label.page)
