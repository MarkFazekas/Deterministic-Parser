"""Reads the items, and the later payments below them."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.thrivecart.v0001.texts import has_label

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Fields
    from deterministic_parser.schemas.invoice.thrivecart.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.thrivecart.v0001.rows import Row


def read_items(document: Document, rows: Sequence[Row], currency: Currency) -> list[Decimal]:
    """Reads the rows, and returns the amounts that are paid now."""
    paid_now = []
    item = document.data
    for row in rows:
        if row.is_later:
            _read_row(item.add_row("later_payments"), row, currency)
            continue
        item = document.data.add_row("items")
        amount = _read_row(item, row, currency)
        if amount is not None:
            paid_now.append(amount)
    return paid_now


def _read_row(fields: Fields, row: Row, currency: Currency) -> Decimal | None:
    if any(map(has_label, (*row.names, *row.notes))):
        return None
    fields.read("description", *row.names)
    fields.read("note", *row.notes)
    return fields.read("amount", row.amount, convert=currency.parse)
