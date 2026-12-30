"""Reads the table and the summary below it."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency, find_currency
from deterministic_parser.schemas.invoice.libristo.v0001.amounts import understand_amounts
from deterministic_parser.schemas.invoice.libristo.v0001.labels import (
    AMOUNT,
    DUE,
    EXCHANGE_RATE,
    PAID,
    SUMMARY,
    SUMMARY_COLUMNS,
)
from deterministic_parser.schemas.invoice.libristo.v0001.read_rows import read_rows
from deterministic_parser.schemas.invoice.libristo.v0001.values import (
    parse_date,
    parse_exchange_rate,
    parse_vat_rate,
)

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.amounts import Amounts
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.libristo.v0001.closing import Closing, Pair
    from deterministic_parser.schemas.invoice.libristo.v0001.find_table import Rows
    from deterministic_parser.schemas.invoice.libristo.v0001.summary import Converted
    from deterministic_parser.schemas.invoice.libristo.v0001.values import Money

DATE = r"[0-9.]+(?=:$)"


def read_table(claims: Claims, rows: Rows, closing: Closing) -> None:
    """Reads the amounts that are understood. In an unknown language the sums have to prove them."""
    amounts = understand_amounts(claims, rows, closing)
    if amounts and (amounts.is_proved or not claims.is_foreign):
        read_rows(claims, rows, amounts)
        _read_closing(claims, closing, amounts)


def _read_closing(claims: Claims, closing: Closing, amounts: Amounts) -> None:
    """Reads each amount if its label is known, or if nothing on the page is."""
    if _read_pair(claims, "total", closing.total, amounts.total):
        derive_currency(claims.document, amounts.total.symbol, closing.total.label.page)
    if amounts.paid and claims.label(amounts.paid.label, PAID):
        claims.read("paid", amounts.paid.amount, convert=amounts.total.parse_same)
    if amounts.due and claims.label(amounts.due.label, DUE):
        claims.read("amount_due", amounts.due.amount, convert=amounts.total.parse_same)
    if amounts.summary:
        _read_summary(claims, closing, amounts.summary)


def _read_pair(claims: Claims, name: str, pair: Pair, total: Money) -> bool:
    if not claims.label(pair.label, AMOUNT):
        return False
    return claims.read(name, pair.amount, convert=total.parse_same)


def _read_summary(claims: Claims, closing: Closing, summary: Converted) -> None:
    title = closing.title
    symbol = summary.title_symbol
    words = title.leave_out(symbol) if title else None
    if not claims.label(words, SUMMARY):
        return
    claims.fix(symbol)
    if claims.label_all(closing.header, SUMMARY_COLUMNS):
        _read_vat_rate(claims, closing, summary.net)
    if summary.exchange_rate:
        _read_exchange_rate(claims, closing.exchange_date, closing.exchange_rate)


def _read_vat_rate(claims: Claims, closing: Closing, net: Money) -> None:
    fields = claims.document.data.add_row("vat_rates")
    rate, *cells = closing.rate
    fields.read("rate", rate, convert=parse_vat_rate)
    for name, cell in zip(("net", "vat", "gross"), cells, strict=True):
        fields.read(name, cell, convert=net.parse_same)
    fields.derive("currency_symbol", net.symbol)
    currency = find_currency(net.symbol)
    if currency:
        fields.derive("currency", currency)
    else:
        message = f'"{net.symbol}" does not say for certain which currency the VAT summary has.'
        claims.document.warn("ambiguous_currency", message, rate.page)
    claims.found["vat_rates"] = net.symbol


def _read_exchange_rate(claims: Claims, date_line: Text | None, printed: Text | None) -> None:
    """Reads the rate and its date, which stands within its label."""
    if date_line is None or printed is None:
        return
    day = date_line.search(DATE)
    if day is None or parse_date(day.text) is None:
        return
    if not claims.label(date_line.leave_out(day), EXCHANGE_RATE):
        return
    claims.read("exchange_rate_date", day, convert=parse_date)
    claims.read("exchange_rate", printed, convert=_parse_rate)
    supply_date = claims.found.get("supply_date")
    if supply_date and supply_date != claims.found["exchange_rate_date"]:
        message = f"The exchange rate is that of {day.text}, which is not the date of supply."
        claims.document.warn("contradictory_date", message, day)


def _parse_rate(text: str) -> Decimal | None:
    exchange_rate = parse_exchange_rate(text)
    return exchange_rate.rate if exchange_rate else None
