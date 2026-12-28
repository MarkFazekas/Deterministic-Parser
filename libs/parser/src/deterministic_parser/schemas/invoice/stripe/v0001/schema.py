"""Reads the invoices and receipts that Stripe makes for its sellers.

From top to bottom: the title with the numbers of the document, the seller and the buyer, a headline with the amount, a
table that may continue on the next pages, the totals, and notes, bank details or payments. The documents of several
years differ in the distances of the lines and in the places of the columns, but not in their parts.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.stripe.v0001.below import Below
from deterministic_parser.schemas.invoice.stripe.v0001.details import read_brand, read_numbers, read_title
from deterministic_parser.schemas.invoice.stripe.v0001.frame import find_top
from deterministic_parser.schemas.invoice.stripe.v0001.header import read_header
from deterministic_parser.schemas.invoice.stripe.v0001.headline import (
    read_headline,
    read_link_and_memo,
    repeat_headline,
)
from deterministic_parser.schemas.invoice.stripe.v0001.labels import LABELS, RECEIPT
from deterministic_parser.schemas.invoice.stripe.v0001.model import StripeData
from deterministic_parser.schemas.invoice.stripe.v0001.pages import (
    read_footers,
    read_notice,
    read_page_numbers,
    repeat_top,
    split_pages,
)
from deterministic_parser.schemas.invoice.stripe.v0001.parties import find_buyer_label, read_parties

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Top
    from deterministic_parser.schemas.invoice.stripe.v0001.labels import Kind


def read(document: Document) -> None:
    """Reads the document from top to bottom."""
    top = find_top(document.pages[0])
    if top is None:
        message = "The title, the headline or the table is not on the first page"
        raise SchemaError(message)
    frame = top.frame
    pages = split_pages(frame, document.pages)
    read_page_numbers(document, pages)
    kind = read_title(document, top)
    if kind is RECEIPT:
        pages[-1] = read_notice(document, frame, pages[-1])
    printed = _read_top(document, top, pages[0].body, kind)
    header = read_header(document, top, pages[0].body.lines)
    read_link_and_memo(document, top, header.lines[0], kind)
    totals = Below(document, frame, header, pages).read(kind, printed)
    headline = repeat_headline(kind, totals, printed)
    read_headline(document, top.headline, headline)
    footer = repeat_top(printed.get(kind.footer_number), headline)
    read_footers(document, frame, pages, footer)


def _read_top(document: Document, top: Top, page: Text, kind: Kind) -> dict[str, str]:
    """Reads what is above the headline."""
    title, headline = top.title, top.headline
    area = page.within(top=title.top - 1, bottom=headline.top)
    label = find_buyer_label(top.frame, area.lines)
    above = area.within(bottom=label.top)
    brand = read_brand(document, top, above)
    numbers = read_numbers(document, top, above, label, kind)
    read_parties(document, top, area, label, brand)
    return numbers


SCHEMA = Schema(model=StripeData, read=read, labels=LABELS)
