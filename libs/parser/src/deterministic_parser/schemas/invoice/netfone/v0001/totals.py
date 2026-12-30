"""Reads the summary, whose numbers are already understood."""

import re
from functools import partial
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.netfone.v0001.arithmetic import parse_base, understand_rounding
from deterministic_parser.schemas.invoice.netfone.v0001.labels import (
    GROSS_TOTAL,
    IN_WORDS,
    NET_TOTAL,
    PAYABLE,
    ROUNDING,
    STATUS,
    TAX_BASE,
    TAX_SUMMARY,
    TOTAL,
    VAT,
)
from deterministic_parser.schemas.invoice.netfone.v0001.values import parse_amount, parse_rate

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.netfone.v0001.rows import Row
    from deterministic_parser.schemas.invoice.netfone.v0001.summary import Pair, Rate, Summary

# Such as "that is -fourteen Ft-", in which the words cannot have a digit but for the cents.
TOTALS = ("net_total", "vat_total", "total")
WORDS = "^[^0-9:-]+ -[^0-9:]+(?: [0-9]{2}/100)?$"


def read_summary(claims: Claims, summary: Summary, symbol: str) -> None:
    """Reads each line whose label is known. An amount that is printed again must be the same."""
    fields = claims.document.data
    net, _, gross = summary.total.cells
    if summary.rounding:
        _read_rounding(claims, summary.rounding)
    if claims.label(summary.total.name, TOTAL):
        for name, cell in zip(TOTALS, summary.total.cells, strict=True):
            fields.read(name, cell, convert=parse_amount)
    _claim_repeated(claims, summary.net, NET_TOTAL, net)
    _claim_repeated(claims, summary.gross, GROSS_TOTAL, gross)
    if claims.label(summary.heading, TAX_SUMMARY):
        _read_rates(claims, summary.rates, symbol)
    _read_words(claims, summary.words, symbol)
    if claims.label(summary.payable.label, PAYABLE):
        fields.read("amount_payable", summary.payable.amount, convert=parse_amount)


def _read_rounding(claims: Claims, row: Row) -> None:
    """Reads the rounding once. Its other columns repeat it, or say one piece without VAT."""
    *others, net, vat, gross = row.cells
    if understand_rounding(row) is not None and claims.label(row.name, ROUNDING):
        claims.document.data.read("rounding", net, convert=parse_amount)
        for cell in (*others, vat, gross):
            claims.document.fixed_text(cell, cell.text)


def _claim_repeated(claims: Claims, pair: Pair, label: Label, printed: Text) -> None:
    """Claims an amount that a column of the totals has too. If it is not the same, it stays a leftover."""
    is_same = pair.amount.text == printed.text
    if claims.label(pair.label, label) and is_same:
        claims.document.fixed_text(pair.amount, printed.text)


def _read_rates(claims: Claims, rates: Sequence[Rate], symbol: str) -> None:
    for rate in rates:
        if claims.label_all((rate.base_label, rate.vat_label), (TAX_BASE, VAT)):
            fields = claims.document.data.add_row("vat_rates")
            fields.read("rate", rate.rate, convert=_parse_percent)
            fields.read("net", rate.base, convert=partial(parse_base, symbol=symbol))
            fields.read("vat", rate.vat, convert=parse_amount)


def _parse_percent(text: str) -> Decimal | None:
    return parse_rate(text.removesuffix("%"))


def _read_words(claims: Claims, words: Text, symbol: str) -> None:
    """Reads the line as it is printed. Nobody compares the words with the total."""
    printed = words.text.removesuffix(f" {symbol}-")
    start = words.find_words(IN_WORDS)
    is_known = start is not None and start.left == words.left
    has_form = re.search(WORDS, printed) is not None
    has_symbol = printed != words.text
    if has_form and has_symbol and (is_known or claims.is_foreign):
        claims.document.data.read("total_in_words", words)
        STATUS.warn_about_lines(claims.document, [words])
