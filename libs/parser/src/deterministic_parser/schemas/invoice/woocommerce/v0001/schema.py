"""Reads the invoices that a plug-in for WooCommerce makes for a shop.

From top to bottom: the seller, the title, the buyer beside the details of the order, a table with the price of each
row, two totals, and a text of the shop. The table can go on on the next pages, below a repeated header.

All distances in the layout are fixed. So a line that comes between two parts moves the next one, or stands too near.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.woocommerce.v0001.details import read_details
from deterministic_parser.schemas.invoice.woocommerce.v0001.footer import read_footer
from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import find_frame, find_header
from deterministic_parser.schemas.invoice.woocommerce.v0001.labels import LABELS, TITLE
from deterministic_parser.schemas.invoice.woocommerce.v0001.language import find_language
from deterministic_parser.schemas.invoice.woocommerce.v0001.model import WooCommerceData
from deterministic_parser.schemas.invoice.woocommerce.v0001.parties import read_buyer, read_seller
from deterministic_parser.schemas.invoice.woocommerce.v0001.table import find_table
from deterministic_parser.schemas.invoice.woocommerce.v0001.top import find_top
from deterministic_parser.schemas.invoice.woocommerce.v0001.totals import (
    claim_label,
    find_amounts,
    read_items,
    read_totals,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds all parts by their places first, because the language of a label depends on the others."""
    first_page = document.pages[0]
    header = find_header(first_page)
    frame = find_frame(header) if header else None
    top = find_top(frame, header, first_page) if header and frame else None
    if header is None or frame is None or top is None:
        return
    table = find_table(document, frame, header)
    amounts = find_amounts(table)
    adds_up = amounts is not None and amounts.are_proved
    language = find_language(document, top, table, adds_up=adds_up)
    claim_label(document, top.title, TITLE, by_place=language.template)
    if top.seller:
        read_seller(document, top.seller)
    if top.buyer:
        read_buyer(document, frame, top.buyer)
    read_details(document, frame, top.details, language)
    if amounts:
        read_items(document, table, amounts, language)
        read_totals(document, table, amounts, language)
        read_footer(document, frame, table.totals[-1].label, table.rest)


SCHEMA = Schema(model=WooCommerceData, read=read, labels=LABELS)
