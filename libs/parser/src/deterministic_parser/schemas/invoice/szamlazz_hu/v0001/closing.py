"""Reads the table and everything below it. The sums show whether the columns are what their headers say."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001 import labels
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import AMOUNTS, NAME
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.items import read_item, understand
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.rates import read_rates
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.sum_check import (
    Numbers,
    RateNumbers,
    find_mismatches,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.title import CONTRADICTION
from deterministic_parser.schemas.sums import MISTAKE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.items import Item
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.table import Table
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.totals import Totals
    from deterministic_parser.schemas.sums import Mismatch


class Closing(NamedTuple):
    """The rows and the totals, whose amounts are understood."""

    items: Sequence[Item | None]
    totals: Totals
    numbers: Numbers | None
    mismatches: Sequence[Mismatch]

    @property
    def agrees(self) -> bool:
        """Tells whether every amount is understood, and all of them agree but for a rounding.

        A product of zero agrees with everything, so it is no proof.
        """
        codes = [code for code, _ in self.mismatches]
        products = [item.numbers.row.product for item in self.items if item]
        return self.numbers is not None and any(products) and MISTAKE not in codes


def understand_closing(table: Table, totals: Totals) -> Closing:
    """Understands all amounts and compares them."""
    items = [understand(row, totals.money) for row in table.rows]
    numbers = _find_numbers([item for item in items if item], totals)
    if numbers is None or None in items:
        return Closing(items, totals, None, ())
    mismatches = list(find_mismatches(numbers, totals.money.decimals))
    return Closing(items, totals, numbers, mismatches)


def read_table(reader: Reader, table: Table, closing: Closing) -> None:
    """Reads the headers, the rows and the sentences below the table on the pages before the last one."""
    if not reader.is_foreign or closing.agrees:
        first, *others = table.headers
        for cell, label in zip(first.cells, labels.HEADERS, strict=True):
            reader.claim(cell, label)
        for header in others:
            reader.repeat([first], [header])
    for item in filter(None, closing.items):
        read_item(reader.document, item, closing.totals.money)
    last_page = table.headers[-1].page
    for sentence in table.sentences:
        if sentence.page < last_page:
            reader.claim(sentence, labels.CONTINUED)


def read_totals(reader: Reader, closing: Closing, kind: str | None) -> None:
    """Reads the sums, the VAT of each rate and the amount to pay."""
    totals = closing.totals
    if reader.is_foreign and not closing.agrees:
        return
    _read_sums(reader, totals)
    if closing.numbers:
        read_rates(reader, totals, closing.numbers)
    if reader.claim(totals.label, labels.TOTAL):
        money = totals.money
        fields = reader.document.data
        fields.read("total", totals.amount, convert=lambda _: money.amount)
        derive_currency(reader.document, money.symbol, totals.amount.page)
    _read_sentence(reader, totals, kind)
    for mismatch in closing.mismatches:
        reader.document.warn(*mismatch)


def _find_numbers(items: Sequence[Item], totals: Totals) -> Numbers | None:
    """Collects the numbers, or nothing if one of the totals is not understood."""
    money = totals.money
    texts = [totals.sums[name].text for name in AMOUNTS]
    texts += [line.amount.text for line in totals.rates]
    amounts = [amount for amount in map(money.parse, texts) if amount is not None]
    if len(amounts) < len(texts):
        return None
    net, vat, gross, *rest = amounts
    names = [line.rate for line in totals.rates]
    rates = list(map(RateNumbers, names, rest, strict=True))
    rows = [item.numbers for item in items]
    return Numbers(rows, net, vat, gross, rates, money.amount)


def _read_sums(reader: Reader, totals: Totals) -> None:
    sums = totals.sums
    if not reader.claim(sums[NAME], labels.SUMS):
        return
    fields = reader.document.data
    for column in AMOUNTS:
        name = f"{column}_total"
        fields.read(name, sums[column], convert=totals.money.parse)


def _read_sentence(reader: Reader, totals: Totals, kind: str | None) -> None:
    """Reads the sentence about the signature, which names the kind of the document."""
    sentence = totals.sentence
    if sentence is None:
        return
    says_proforma = labels.UNSIGNED_PROFORMA.is_known(sentence.text)
    label = labels.UNSIGNED_PROFORMA if says_proforma else labels.UNSIGNED
    is_proforma = kind == "proforma"
    is_read = reader.read_sentence("signature_note", sentence, label)
    is_certain = is_read and not reader.is_foreign
    if kind and is_certain and says_proforma != is_proforma:
        message = f'The title says that this is of the kind "{kind}", but "{sentence.text}" says something else.'
        reader.document.warn(CONTRADICTION, message, sentence)
