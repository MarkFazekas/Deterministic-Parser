"""Reads the receipts that Teachable makes for the schools on its platform.

From top to bottom: the name of the school, a heading with the product, the contact beside the addresses, the order
beside the payment, a table with the product and the totals, and the school beside the platform. Every part can be
missing, except for the totals and the platform.
"""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.document_type import Invoice
from deterministic_parser.schemas.invoice.teachable.v0001.end import read_end
from deterministic_parser.schemas.invoice.teachable.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.teachable.v0001.purchase import read_table
from deterministic_parser.schemas.invoice.teachable.v0001.table import find_rows, find_start, find_total
from deterministic_parser.schemas.invoice.teachable.v0001.top import read_parts, split_top
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from deterministic_parser.schema import Document

# The space above and below the content of each page, in points. The lines of a browser stand in it.
MARGINS = (36, 36)


class TeachableData(Invoice):
    """The data of a receipt. It has no due date, because it is already paid.

    Its number is printed as an order number or as an invoice number, and there is never more than one.
    """

    currency: str
    total: Decimal
    # As it is printed at the amounts, such as "$".
    currency_symbol: str
    purchase_date: date | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    # The layout has no labels for the lines of the addresses.
    buyer: str | None = None
    buyer_tax_id: str | None = None
    delivery_address: str | None = None
    # The way of payment and the name of the payer, which have no labels.
    payment_method: str | None = None
    product: str | None = None
    product_id: str | None = None
    price: Decimal
    discount_code: str | None = None
    # With its printed sign, so it is negative.
    discount: Decimal | None = None
    subtotal: Decimal
    # In percent.
    tax_rate: Decimal | None = None
    tax: Decimal
    school: str | None = None
    # The owner of the school.
    provider: str | None = None
    # The platform with its address.
    supplier: str
    supplier_tax_id: str | None = None


def read(document: Document) -> None:
    """Reads the receipt from the total, whose place is certain, to both ends."""
    browser_lines = find_browser_lines(document.pages)
    pages = map(browser_lines.leave_out, document.pages)
    lines = [line for page in pages for line in page.lines]
    total = find_total(lines, TextFlow.between(document.pages, MARGINS))
    frame = total.frame
    browser_lines.claim(document, left=frame.left, right=frame.right)
    start = find_start(lines, total)
    top = split_top(frame, lines[:start])
    rows = find_rows(frame, lines[start : total.line_count])
    read_table(document, rows, total, top.heading)
    read_parts(document, frame, top.parts)
    # The amount of the total and its label are two lines.
    below = lines[total.line_count + 2 :]
    read_end(document, total, below, top.school)


SCHEMA = Schema(model=TeachableData, read=read, labels=LABELS)
