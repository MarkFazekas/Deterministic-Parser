"""Understands the amounts of the table, and reads the items and the totals."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.woocommerce.v0001.amounts import find_currency_of, parse_quantity
from deterministic_parser.schemas.invoice.woocommerce.v0001.labels import HEADER_LABELS, SUBTOTAL, TOTAL
from deterministic_parser.schemas.sums import ZERO

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.woocommerce.v0001.language import Language
    from deterministic_parser.schemas.invoice.woocommerce.v0001.table import Table


class Amounts(NamedTuple):
    """The amounts of the whole table, all in the currency of the total."""

    currency: Currency
    items: Sequence[Decimal]
    subtotal: Decimal
    total: Decimal

    @property
    def are_proved(self) -> bool:
        """Tells whether the prices are those of the rows, and nothing else is in the total."""
        printed_sum = sum(self.items, ZERO)
        return bool(self.items) and printed_sum == self.subtotal == self.total


def find_amounts(table: Table) -> Amounts | None:
    """Understands all amounts, or none of them if one is unclear."""
    if not table.totals:
        return None
    subtotal, total = (each.amount.text for each in table.totals)
    currency = find_currency_of(total)
    if currency is None:
        return None
    printed = [subtotal, total, *(row.amount.text for row in table.rows)]
    amounts = [amount for amount in map(currency.parse, printed) if amount is not None]
    if len(amounts) != len(printed):
        return None
    first, second, *items = amounts
    return Amounts(currency, items, first, second)


def claim_label(document: Document, text: Text, label: Label, *, by_place: bool) -> bool:
    """Claims a label, in another language only if its place is enough."""
    return document.label_by_place(text, label) if by_place else document.label(text, label)


def read_items(document: Document, table: Table, amounts: Amounts, language: Language) -> None:
    """Reads the headers and the rows below them."""
    for header in table.headers:
        columns = zip(header.cells, HEADER_LABELS, strict=True)
        for cell, label in columns:
            claim_label(document, cell, label, by_place=language.template)
    for row in table.rows:
        fields = document.data.add_row("items")
        fields.read("description", *row.names)
        fields.read("quantity", row.quantity, convert=parse_quantity)
        fields.read("amount", row.amount, convert=amounts.currency.parse)


def read_totals(document: Document, table: Table, amounts: Amounts, language: Language) -> None:
    """Reads the two rows, and tells what does not add up."""
    subtotal, total = table.totals
    parse = amounts.currency.parse
    if claim_label(document, subtotal.label, SUBTOTAL, by_place=language.totals):
        document.data.read("subtotal", subtotal.amount, convert=parse)
    if claim_label(document, total.label, TOTAL, by_place=language.totals):
        document.data.read("total", total.amount, convert=parse)
    derive_currency(document, amounts.currency.symbol, total.amount.page)
    if sum(amounts.items, ZERO) != amounts.subtotal:
        document.warn("amounts_do_not_add_up", "The items do not add up to the subtotal.")
    if amounts.subtotal != amounts.total:
        document.warn("amounts_do_not_add_up", "The amounts do not add up to the total.")
