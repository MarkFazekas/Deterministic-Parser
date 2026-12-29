"""Reads the invoices of the billing service billzone.

From top to bottom: a title beside the seller and its bank, the customer beside the details of the invoice, a table that
can go on on the next pages, a comment, the sums of each VAT rate, and the amount to pay. All labels are printed in two
languages, and the English wording says what they mean.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.billzone.v0001.check import find_title, is_item_header
from deterministic_parser.schemas.invoice.billzone.v0001.closing import read_table
from deterministic_parser.schemas.invoice.billzone.v0001.footer import read_left_columns, repeat_middle, split_page
from deterministic_parser.schemas.invoice.billzone.v0001.labels import CUSTOMER, LABELS, TITLE
from deterministic_parser.schemas.invoice.billzone.v0001.model import BillzoneData
from deterministic_parser.schemas.invoice.billzone.v0001.people import read_boxes
from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader
from deterministic_parser.schemas.invoice.billzone.v0001.seller import read_top
from deterministic_parser.schemas.invoice.billzone.v0001.title import read_title, split_title

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billzone.v0001.footer import Page


# The values in the boxes stand higher than their labels.
ABOVE_BOXES = 3


def read(document: Document) -> None:
    """Reads the document from top to bottom."""
    reader = Reader(document)
    pages = [split_page(page) for page in document.pages]
    first = pages[0].body
    header = next(filter(is_item_header, first.lines), None)
    cell = find_title(first)
    if header is None or cell is None:
        message = "The title or the header of the table is not on the first page"
        raise SchemaError(message)
    title = split_title(cell)
    if title:
        reader.remember(title.second, TITLE)
    _read_people(reader, first.within(bottom=header.top), cell, pages)
    bodies = [page.body for page in pages]
    read_table(reader, bodies, first.lines.index(header))
    accepted = reader.claim_seconds()
    if title and title.second in accepted:
        read_title(reader, title)


def _read_people(reader: Reader, region: Text, title: Text, pages: Sequence[Page]) -> None:
    """Reads what stands above the table, and the footer of all pages, which repeats a part of it."""
    read_left_columns(reader, pages)
    customer = region.find_words(CUSTOMER.first)
    if customer is None:
        return
    top = region.within(bottom=customer.top - ABOVE_BOXES).leave_out(title)
    if read_top(reader, top, pages[0].middle):
        repeat_middle(reader, pages)
    read_boxes(reader, region.within(top=customer.top - ABOVE_BOXES))


SCHEMA = Schema(model=BillzoneData, read=read, labels=LABELS)
