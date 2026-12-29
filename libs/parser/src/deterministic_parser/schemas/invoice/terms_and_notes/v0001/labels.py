"""The labels of the layout, which are only known in English.

Most parts can be missing, and another wording at the same place would mean something else, such as "Shipped to" for
"Billed to" or "Total" for "Amount Paid". So the wording is needed. Only the headings of the names and of the terms
may be unknown ones, because the text below them is free and their place says what it is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE = Label("title", "RECEIPT")
BUYER = Label("buyer", "Billed to")
RECEIPT_NUMBER = Label("receipt number", "Receipt No")
PAYMENT_DATE = Label("payment date", "Date Paid")
NAME = Label("item name", "ITEM NAME")
PRICE = Label("price", "PRICE")
QUANTITY = Label("quantity", "QTY")
ITEM_SUBTOTAL = Label("item subtotal", "SUBTOTAL")
SUBTOTAL = Label("subtotal", "Subtotal")
DISCOUNT = Label("discount", "Discount")
TOTAL = Label("total", "Total")
AMOUNT_PAID = Label("amount paid", "Amount Paid")
TERMS = Label("terms", "Terms & Notes")

NUMBER_HEADERS = (PRICE, QUANTITY, ITEM_SUBTOTAL)
# Nobody writes these in a name or an address.
CLEAR_LABELS = (BUYER, RECEIPT_NUMBER, PAYMENT_DATE, NAME, AMOUNT_PAID, TERMS)
LABELS = (
    TITLE,
    BUYER,
    RECEIPT_NUMBER,
    PAYMENT_DATE,
    NAME,
    *NUMBER_HEADERS,
    SUBTOTAL,
    DISCOUNT,
    TOTAL,
    AMOUNT_PAID,
    TERMS,
)


def has_label(line: Text) -> bool:
    """Tells whether a line of the terms has a label of the layout, so that it may be no part of the terms.

    Terms can have words such as "Discount" and "amount paid", so these count only as they are printed as a label.
    """
    is_inside = any(map(line.find_words, CLEAR_LABELS))
    return is_inside or any(_starts_with(line, label) for label in LABELS)


def _starts_with(line: Text, label: Label) -> bool:
    """Tells whether a line starts with a label in any case, and not with a sentence such as "Discount codes"."""
    found = line.find_words(label, any_case=True)
    if found is None or found.left != line.left:
        return False
    rest = line.leave_out(found)
    return not rest or not rest.text[0].isalpha()
