"""Reads the invoices of Wise Classic, the Word file that Wise offers.

From top to bottom: the seller, the buyer, the table with the title, the number and the date beside it, and the totals
beside which stand the terms and the bank details. The table and what follows it may continue on the next pages.
"""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from pydantic import BaseModel

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.document_type import Invoice
from deterministic_parser.schemas.invoice.wise_classic.v0001.closing import BANK_DETAILS, TERMS, read_closing
from deterministic_parser.schemas.invoice.wise_classic.v0001.header import find_header, make_frame
from deterministic_parser.schemas.invoice.wise_classic.v0001.items import COLUMNS, NOT_READ, read_columns, read_items
from deterministic_parser.schemas.invoice.wise_classic.v0001.language import list_possible_labels
from deterministic_parser.schemas.invoice.wise_classic.v0001.pages import read_pages
from deterministic_parser.schemas.invoice.wise_classic.v0001.rows import find_totals
from deterministic_parser.schemas.invoice.wise_classic.v0001.table import Table
from deterministic_parser.schemas.invoice.wise_classic.v0001.top import TOP_LABELS, read_top
from deterministic_parser.schemas.invoice.wise_classic.v0001.totals import TOTAL_LABELS, read_totals

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


class Item(BaseModel):
    """A row of the table."""

    description: str | None = None
    unit_cost: Decimal | None = None
    quantity: Decimal | None = None
    amount: Decimal | None = None


class WiseClassicData(Invoice):
    """The data of an invoice. The layout has no due date, and prints every row of the totals but the discount."""

    total: Decimal
    # As it is printed at the amounts, such as "$".
    currency_symbol: str
    seller_name: str | None = None
    # The layout has no labels for the lines of the addresses and the contacts.
    seller_address: str | None = None
    seller_contact: str | None = None
    buyer: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    # With its printed sign, so it is negative.
    discount: Decimal | None = None
    # In percent.
    tax_rate: Decimal
    tax: Decimal
    terms: str | None = None
    # One text, because a long line that wraps looks like the next one, also where the next one has no label.
    bank_details: str | None = None


def read(document: Document) -> None:
    """Reads the invoice."""
    headers = filter(None, map(find_header, document.pages))
    header = next(headers, None)
    if header is None:
        message = "The header of the table is missing"
        raise SchemaError(message)
    frame = make_frame(header, document.pages)
    parts = read_pages(document, frame, header)
    totals = find_totals(frame, parts.closing)
    is_foreign = document.is_foreign(list_possible_labels(frame, header, parts))
    read_top(document, frame, header, parts, is_foreign=is_foreign)
    # Without its header, nobody knows what the table adds up to.
    items = [NOT_READ]
    if read_columns(document, header):
        found = Table(frame, header).find_items(parts.table)
        items = read_items(document, found, totals.style)
    read_totals(document, totals, items, is_foreign=is_foreign)
    if len(totals.rows) > 1:
        read_closing(document, frame, parts.closing, totals.rows[1].label)


LABELS = (*TOP_LABELS, *COLUMNS, *TOTAL_LABELS, TERMS, BANK_DETAILS)
SCHEMA = Schema(model=WiseClassicData, read=read, labels=LABELS)
