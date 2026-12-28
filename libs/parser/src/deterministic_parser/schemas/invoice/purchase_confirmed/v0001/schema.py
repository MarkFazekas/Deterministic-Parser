"""Reads the receipts titled "Your purchase is confirmed", which a platform for courses makes for many sellers.

From top to bottom: the seller beside its address, the title beside the paid amount, five columns with the buyer and
the numbers of the receipt, one product with its price, and the totals. A user prints the page with a browser.

All distances in the layout are fixed. So a text that comes between two parts moves the next one, or stands too near.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.currencies import count_usual_decimals
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import find_mistakes
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.details import read_details
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.model import PurchaseConfirmedData
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.product import read_product
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.top import read_header, read_paid
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.totals import Totals

if TYPE_CHECKING:
    from deterministic_parser.schema import Document

REQUIRED = frozenset(("amount_paid", "price", "subtotal", "total"))


def read(document: Document) -> None:
    """Reads the receipt from top to bottom."""
    browser_lines = find_browser_lines(document.pages)
    parts = find_parts(list(map(browser_lines.leave_out, document.pages)))
    browser_lines.claim(document, left=parts.frame.left, right=parts.frame.right)
    read_header(document, parts)
    paid = read_paid(document, parts)
    details = read_details(document, parts)
    if paid is None:
        return
    price = read_product(document, parts, details, paid.currency)
    totals = Totals(document, parts.frame, paid.currency)
    totals.read(parts)
    amounts = totals.amounts | {"amount_paid": paid.amount}
    if price is not None:
        amounts["price"] = price
    if amounts.keys() >= REQUIRED:
        decimals = count_usual_decimals(paid.currency.code)
        for mistake in find_mistakes(amounts, totals.coupon, decimals):
            document.warn("amounts_do_not_add_up", mistake)


SCHEMA = Schema(model=PurchaseConfirmedData, read=read, labels=LABELS)
