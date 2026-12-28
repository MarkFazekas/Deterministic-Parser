"""The labels of the receipt. Each part can be missing, so only a known wording tells what a label stands for."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label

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
TOP_LABELS = (CONTACT, *ADDRESSES, PAYMENT, TAX_ID, *ORDER)
LABELS = (*TOP_LABELS, PRODUCT_ID, DISCOUNT, SUBTOTAL, TAX, TOTAL, PROVIDER, SUPPLIER)
# A colon after a word, as in "Phone: 5", but not in a time.
COLON = r"(?<![0-9]):|:(?![0-9])"


def has_label(lines: Sequence[Text]) -> bool:
    """Tells whether a line has a label in it, known or not. Then nobody knows where the text before it ends."""
    return any(has_known_label(line) or is_labelled(line) for line in lines)


def has_known_label(line: Text) -> bool:
    """Tells whether a line is a known label, or has one of those that cannot be a part of a sentence."""
    wording = line.text
    is_whole = any(label.resembles(wording) for label in LABELS)
    return is_whole or any(map(line.find_words, TOP_LABELS))


def is_labelled(line: Text) -> bool:
    """Tells whether a line has the form of a label with a text, such as "Phone: 5"."""
    return line.search(COLON) is not None
