"""Reads the invoices of the sales platform elopage, which sells for many shops.

From top to bottom: the shop beside the seller, the buyer, a title with the numbers of the invoice, a table that may
continue on the next pages, the totals and notes about the VAT. A page of its own has the details of the payment.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.elopage.v0001.check import find_header
from deterministic_parser.schemas.invoice.elopage.v0001.closing import read_totals
from deterministic_parser.schemas.invoice.elopage.v0001.footer import read_ends, split_pages
from deterministic_parser.schemas.invoice.elopage.v0001.frame import make_frame
from deterministic_parser.schemas.invoice.elopage.v0001.items import read_table
from deterministic_parser.schemas.invoice.elopage.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.elopage.v0001.model import ElopageData
from deterministic_parser.schemas.invoice.elopage.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.elopage.v0001.payment import find_update_date, read_payment
from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader
from deterministic_parser.schemas.invoice.elopage.v0001.reference import read_numbers
from deterministic_parser.schemas.invoice.elopage.v0001.top import read_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Reads the invoice from top to bottom."""
    header = find_header(document.pages[0])
    if header is None:
        message = "The header of the table is not on the first page"
        raise SchemaError(message)
    frame = make_frame(header)
    pages = split_pages(document, frame)
    read_ends(document, pages)
    parts = find_parts(frame, header, pages)
    updated = find_update_date(frame, parts.payment)
    reader = Reader(document, frame, is_foreign=parts.is_foreign, updated=updated)
    read_top(reader, parts.top)
    printed = read_numbers(reader, parts.top, parts.confirmed)
    total = parts.totals.total.money
    read_table(reader, parts.table, total.symbol)
    read_totals(reader, parts.totals, parts.confirmed.get("total", ""))
    if parts.payment:
        read_payment(reader, parts.payment, printed, total)
    for mistake in parts.mistakes or ():
        document.warn("amounts_do_not_add_up", mistake)


SCHEMA = Schema(model=ElopageData, read=read, labels=LABELS)
