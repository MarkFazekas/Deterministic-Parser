"""The labels of the receipt. Each part can be missing, so only a known wording tells what a label stands for."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.teachable.v0001.flow import find_start

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

CONTACT = Label("contact", "Contact Information")
BILLING = Label("billing address", "Billing Info")
DELIVERY = Label("delivery address", "Delivery Address")
PAYMENT = Label("payment method", "Payment Method")
INVOICE_NUMBER = Label("invoice number", "Order Number:", "Invoice Number:")
PURCHASE_DATE = Label("purchase date", "Purchased Date:")
ISSUE_DATE = Label("issue date", "Issued Date:")
TAX_ID = Label("tax ID", "Tax ID:")
PRODUCT_ID = Label("product ID", "(ID:)")
DISCOUNT = Label("discount", "Discount", "Discount ()")
SUBTOTAL = Label("subtotal", "Subtotal")
TAX = Label("tax", "Tax", "Tax ()")
TOTAL = Label("total", "Total ()")
PROVIDER = Label("provider", "Provider")
SUPPLIER = Label("supplier", "Supplier")

ADDRESSES = (BILLING, DELIVERY)
DATES = (PURCHASE_DATE, ISSUE_DATE)
ORDER = (INVOICE_NUMBER, *DATES)
# They have their text on the same line.
BEFORE_TEXT = (TAX_ID, *ORDER)
TOP_LABELS = (CONTACT, *ADDRESSES, PAYMENT, *BEFORE_TEXT)
LABELS = (*TOP_LABELS, PRODUCT_ID, DISCOUNT, SUBTOTAL, TAX, TOTAL, PROVIDER, SUPPLIER)


def has_label(lines: Sequence[Text]) -> bool:
    """Tells whether a line is a label, or starts with one. Then nobody knows where the text above it ends."""
    return any(map(_is_label, lines))


def _is_label(line: Text) -> bool:
    wording = line.text
    is_whole = any(label.resembles(wording) for label in LABELS)
    return is_whole or any(find_start(line, label) for label in BEFORE_TEXT)
