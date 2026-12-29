"""Reads the rows of the totals, and checks whether all amounts add up."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.stripe.v0001.amounts import parse_percentage
from deterministic_parser.schemas.invoice.stripe.v0001.sum_check import Amounts, find_mistakes, is_rate_of
from deterministic_parser.schemas.invoice.stripe.v0001.totals import (
    DISCOUNT_ROW,
    LAST_ROW,
    NOTE_ROW,
    PLAIN_ROWS,
    TAX_ROW,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.stripe.v0001.labels import Kind
    from deterministic_parser.schemas.invoice.stripe.v0001.totals import TotalRow, Totals
    from deterministic_parser.schemas.sums import ItemAmounts

    Parse = Callable[[str], Decimal | None]

# The parts of labels such as `Example VAT (8.25% on $271.62)` and `WELCOME ($12.00 off)`.
NAME = r"^[\s\S]+(?=\s\([^()]+\)$)"
RATE = r"(?<=\()[^()]+%(?=\son\s[^()]+\)$)"
BASE = r"(?<=%\son\s)[^()]+(?=\)$)"
OFF = r"(?<=\()[^()]+(?=\soff\)$)"
TAX_WORDS = ((r"\((?=[^()]+\)$)", "("), (r"on(?=\s[^()]+\)$)", "on"), (r"\)$", ")"))
DISCOUNT_WORDS = ((r"\((?=[^()]+\)$)", "("), (r"off\)$", "off)"))


def read_totals(
    document: Document, totals: Totals, kind: Kind, items: Sequence[ItemAmounts], *, item_count: int
) -> None:
    """Reads all rows, and warns if the amounts do not add up. `items` has only the clear ones of all `item_count`."""
    reader = _RowReader(document, totals.currency, kind)
    for row in totals.rows:
        reader.read(row)
    _derive_currency(document, totals)
    are_rows_read = reader.amounts.count == totals.amount_count
    are_all_read = are_rows_read and len(items) == item_count
    for mistake in find_mistakes(items, reader.amounts, totals.currency.decimals, are_all_read=are_all_read):
        document.warn(*mistake)


def _derive_currency(document: Document, totals: Totals) -> None:
    """Stores the currency; the code behind the amount says which one the symbol means."""
    currency = totals.currency
    if currency.printed == currency.symbol:
        derive_currency(document, currency.symbol, totals.last_line.page)
    else:
        document.data.derive("currency_symbol", currency.symbol)
        document.data.derive("currency", currency.printed)


class _RowReader:
    """Reads one row after another, and remembers the amounts."""

    def __init__(self, document: Document, currency: Currency, kind: Kind) -> None:
        self.amounts = Amounts()
        self._document = document
        self._currency = currency
        self._last = kind.amount

    def read(self, row: TotalRow) -> None:
        """Reads a row, unless its label is not known."""
        label = _join(self._document, row)
        plain = dict((*PLAIN_ROWS, (LAST_ROW, self._last[1])))
        if row.amount is None:
            self._document.data.add_row(NOTE_ROW).read("text", label)
        elif row.name == TAX_ROW:
            self._read_tax(label, row.amount)
        elif row.name == DISCOUNT_ROW:
            self._read_discount(label, row.amount)
        elif row.name:
            self._document.label(label, plain[row.name])
            self._read_plain(row.name, row.amount)

    def _read_plain(self, name: str, printed: Text) -> None:
        """Reads the amount of a row whose label is nothing but its name."""
        is_last = name == LAST_ROW
        field = self._last[0] if is_last else name
        parse = self._currency.parse_last if is_last else self._currency.parse_amount
        amount = self._document.data.read(field, printed, convert=parse)
        if amount is not None:
            self.amounts.plain[name] = amount

    def _read_tax(self, label: Text, printed: Text) -> None:
        """Reads the name, the rate and the base of a tax out of its label."""
        rate = _find(label, RATE, parse_percentage)
        base = _find(label, BASE, self._currency.parse_amount)
        amount = self._currency.parse_amount(printed.text)
        if rate is None or base is None or amount is None:
            return
        tax = (rate, base, amount)
        is_right = is_rate_of(*tax, self._currency.decimals)
        # The two lines of a broken number are one only if the tax fits.
        if _is_broken(label) and not is_right:
            return
        self.amounts.taxes.append(tax)
        entry = self._document.data.add_row("taxes")
        entry.read("name", label.search(NAME))
        entry.read("rate", label.search(RATE), convert=lambda _: rate)
        entry.read("base", label.search(BASE), convert=lambda _: base)
        entry.read("amount", printed, convert=lambda _: amount)
        self._claim_words(label, TAX_WORDS)

    def _read_discount(self, label: Text, printed: Text) -> None:
        """Reads the name of a discount and how much it takes off, which is an amount or a percentage."""
        percentage = _find(label, OFF, parse_percentage)
        reduction = _find(label, OFF, self._currency.parse_amount)
        amount = self._currency.parse_amount(printed.text)
        is_clear = percentage is not None or reduction is not None
        if amount is None or amount > 0 or not is_clear:
            return
        self.amounts.discounts.append(amount)
        entry = self._document.data.add_row("discounts")
        entry.read("name", label.search(NAME))
        if percentage is None:
            entry.read("amount_off", label.search(OFF), convert=lambda _: reduction)
        else:
            entry.read("percent_off", label.search(OFF), convert=lambda _: percentage)
        entry.read("amount", printed, convert=lambda _: amount)
        self._claim_words(label, DISCOUNT_WORDS)

    def _claim_words(self, label: Text, words: Sequence[tuple[str, str]]) -> None:
        for pattern, wording in words:
            found = label.search(pattern)
            if found:
                self._document.fixed_text(found, wording)


def _join(document: Document, row: TotalRow) -> Text:
    page = document.pages[row.lines[0].page - 1]
    return page.pick(row.lines)


def _find(label: Text, pattern: str, parse: Parse) -> Decimal | None:
    """Understands a number inside a label, in which a line break can be anywhere."""
    found = label.search(pattern)
    if found is None:
        return None
    joined = re.sub(r"(?<=[0-9,.])\n", "", found.text)
    return parse(joined.replace("\n", " "))


def _is_broken(label: Text) -> bool:
    """Tells whether a line of a label starts inside a number."""
    return re.search(r"[0-9,.]\n[0-9,.%]", label.text) is not None
