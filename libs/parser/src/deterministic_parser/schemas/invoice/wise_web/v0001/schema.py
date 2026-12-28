"""Reads the invoices of the Wise web generator.

From top to bottom: a title, a grid of six labels, a table that may continue on the next pages, the terms beside the
totals, and the bank details.
"""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from pydantic import BaseModel

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.document_type import Invoice
from deterministic_parser.schemas.invoice.wise_web.v0001.closing import BANK_DETAILS, TERMS, read_closing
from deterministic_parser.schemas.invoice.wise_web.v0001.table import COLUMNS, find_table, read_header, read_items
from deterministic_parser.schemas.invoice.wise_web.v0001.top import TOP_LABELS, read_top
from deterministic_parser.schemas.invoice.wise_web.v0001.totals import (
    TOTAL_LABELS,
    find_total,
    read_totals,
    split_lines,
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
    browser_lines = find_browser_lines(document.pages)
    pages = list(map(browser_lines.leave_out, document.pages))
    table = find_table(pages)
    browser_lines.claim(document, left=table.start, right=table.end)
    top = read_top(document, table, pages)
    item_lines, closing = split_lines(table, read_header(document, table, pages))
    items = read_items(document, table, item_lines, top.second)
    total = find_total(closing)
    printed = (*top.labels, *table.header.cells, *closing.cells)
    is_foreign = document.is_foreign(printed)
    read_totals(document, closing, total, items, is_foreign=is_foreign)
    read_closing(document, closing, total, is_foreign=is_foreign)


LABELS = (*TOP_LABELS, *COLUMNS, *TOTAL_LABELS, TERMS, BANK_DETAILS)
SCHEMA = Schema(model=WiseWebData, read=read, labels=LABELS)
