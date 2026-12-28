"""Reads the invoices of the Wise web generator.

From top to bottom: a title, a grid of six labels, a table that may continue on the next pages, the terms beside the
totals, and the bank details.
"""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from functools import partial
from itertools import takewhile
from typing import TYPE_CHECKING

from pydantic import BaseModel

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.document_type import Invoice
from deterministic_parser.schemas.invoice.wise_web.v0001.closing import read_closing
from deterministic_parser.schemas.invoice.wise_web.v0001.table import find_table, read_header, read_items
from deterministic_parser.schemas.invoice.wise_web.v0001.top import read_top
from deterministic_parser.schemas.invoice.wise_web.v0001.totals import (
    find_rows,
    find_total,
    is_above_totals,
    read_totals,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


class Item(BaseModel):
    """A row of the table."""

    description: str | None = None
    unit_cost: Decimal | None = None
    quantity: Decimal | None = None
    amount: Decimal | None = None


class WiseWebData(Invoice):
    """The data of an invoice. The rows of the totals are always printed, except for the discount."""

    total: Decimal
    # As it is printed at the total, such as "US$".
    currency_symbol: str
    purchase_order: str | None = None
    # The layout has no labels for the lines of the two addresses.
    seller: str | None = None
    buyer: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    # With its printed sign, so it is usually negative.
    discount: Decimal | None = None
    # In percent.
    tax_rate: Decimal
    tax: Decimal
    shipping: Decimal
    terms: str | None = None
    bank_details: str | None = None


def read(document: Document) -> None:
    """Reads the invoice from top to bottom."""
    table = find_table(document.pages)
    read_top(document, table)
    lines = read_header(document, table)
    is_item = partial(is_above_totals, table)
    item_lines = list(takewhile(is_item, lines))
    closing = lines[len(item_lines) :]
    items = read_items(document, table, item_lines)
    total = find_total(closing, table)
    read_totals(document, find_rows(closing, total, table), total, items)
    read_closing(document, table, closing, total.line_count)


SCHEMA = Schema(model=WiseWebData, read=read)
