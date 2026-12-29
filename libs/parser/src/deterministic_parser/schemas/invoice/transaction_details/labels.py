"""The labels of the layout.

Any part of the page can be missing, and the next ones move up. So a place never tells what a text is, and each label
needs its known wording. The name of the payment provider and its own texts are no labels: they are read as they are.
"""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

PAGE_TITLE = Label("title of the page", "Transaction details", "Invoice")

# The fields, in rows of up to four columns.
DATE = Label("date of the transaction", "Date")
TYPE = Label("type of the transaction", "Transaction type")
TRANSACTION_ID = Label("transaction ID", "Transaction ID")
GROSS = Label("gross amount", "Gross amount")
STATUS = Label("status of the transaction", "Transaction status")
INVOICE_ID = Label("invoice ID", "Invoice ID")
AGREEMENT_ID = Label("billing agreement ID", "Billing Agreement ID")
REASON = Label("reason", "Reason")
NOTE = Label("note to the receiver", "Note to")

BILLING_ADDRESS = Label("billing address", "Billing address")
TRACKING = Label("tracking information", "Tracking Information")
ACTIVITY = Label("transaction activity", "Transaction Activity")
ORDER = Label("order details", "Order details")
AMOUNTS = Label("amount details", "Amount details")
CUSTOMER = Label("customer details", "Customer details")
MEMO = Label("memo", "Memo")

ACTIVITY_TYPE = Label("type of the activity", "Type")
DETAILS_COLUMN = Label("details of the activity", "Details")
FEE_COLUMN = Label("fee of the activity", "Fee amount")
NET_COLUMN = Label("net amount of the activity", "Net amount")

ITEM_ID = Label("item ID", "Item ID")
NAME_COLUMN = Label("item name", "Item name")
QUANTITY = Label("quantity", "Quantity")
PRICE = Label("price", "Price")
SUBTOTAL = Label("subtotal", "Subtotal")

AMOUNT_NAME = Label("name of the amount", "Item")
PURCHASE_TOTAL = Label("purchase total", "Purchase Total")
SALES_TAX_ROW = Label("sales tax", "Sales Tax")
SHIPPING_ROW = Label("shipping amount", "Shipping Amount")
HANDLING_ROW = Label("handling amount", "Handling Amount")
INSURANCE_ROW = Label("insurance amount", "Insurance Amount")
DISCOUNT_ROW = Label("discount", "Discount")
GROSS_ROW = Label("gross amount in the details", "Gross Amount")
NET_ROW = Label("net amount in the details", "Net Amount")

CARD_DETAILS = Label("details of the card", "Card and the Processor Response Details")
CONTACT = Label("contact information", "Contact information")
RECEIVER_STATUS = Label("status of the receiver", "The receiver of this payment is")
HELP = Label("help", "Need help?")

# In the order in which they are printed. The gross amount has a place of its own.
FIELDS = (DATE, TYPE, TRANSACTION_ID, STATUS, INVOICE_ID, AGREEMENT_ID, REASON, NOTE)
SECTIONS = (BILLING_ADDRESS, TRACKING, ACTIVITY, ORDER, AMOUNTS, CUSTOMER, MEMO)
ACTIVITY_COLUMNS = (DATE, ACTIVITY_TYPE, DETAILS_COLUMN, GROSS, FEE_COLUMN, NET_COLUMN)
ORDER_COLUMNS = (ITEM_ID, NAME_COLUMN, QUANTITY, PRICE, SUBTOTAL)
AMOUNT_COLUMNS = (AMOUNT_NAME, SUBTOTAL)
AMOUNT_ROWS = (
    PURCHASE_TOTAL,
    SALES_TAX_ROW,
    SHIPPING_ROW,
    HANDLING_ROW,
    INSURANCE_ROW,
    DISCOUNT_ROW,
    GROSS_ROW,
    NET_ROW,
)

# Nobody writes these into a name, an address or a note. The other labels are usual words, such as "Date".
CLEAR_LABELS = (
    TYPE,
    TRANSACTION_ID,
    GROSS,
    STATUS,
    INVOICE_ID,
    AGREEMENT_ID,
    BILLING_ADDRESS,
    TRACKING,
    ACTIVITY,
    ORDER,
    AMOUNTS,
    CUSTOMER,
    FEE_COLUMN,
    NET_COLUMN,
    ITEM_ID,
    NAME_COLUMN,
    PURCHASE_TOTAL,
    SALES_TAX_ROW,
    SHIPPING_ROW,
    HANDLING_ROW,
    INSURANCE_ROW,
    CARD_DETAILS,
    CONTACT,
    RECEIVER_STATUS,
    HELP,
)
USUAL_LABELS = (NOTE, DATE, REASON, MEMO, QUANTITY, PRICE, SUBTOTAL, DISCOUNT_ROW)
# Single words that count as labels only if nothing else stands beside them, and the rest of the rows.
TABLE_LABELS = (ACTIVITY_TYPE, DETAILS_COLUMN, AMOUNT_NAME, GROSS_ROW, NET_ROW)
LABELS = (PAGE_TITLE, *CLEAR_LABELS, *USUAL_LABELS, *TABLE_LABELS)
# What happened to a payment. No page that proves how a refund is printed is known, so it must not look like a payment.
RETURNED = re.compile(
    r"(?i)refund|revers|return|charge\s?back|dispute|cancel|denied|decline|fail|pending|unpaid|\bpaid\b|"
    r"\bvoid|expired|\bhold\b|received|conversion|convert|reimburse|money\s?back|\bblock(?:ed)?\b|reject|"
    r"\bnot\s+(?:yet\s+)?(?:complete|verified|confirmed|processed|accepted)"
)
# A line that has nothing but such a state. A name or a street can start like one, as in "Pending Lane 5".
STATE = re.compile(
    r"(?i)(?:(?:not|partially|fully|on|payment)\s+)*"
    "(?:refunded|reimbursed|reversed|returned|disputed|canceled|cancelled|denied|declined|rejected|blocked|failed|"
    "pending|unpaid|paid|voided|expired|hold|received|converted|completed|(?:un)?verified)"
)


def are_known(texts: Sequence[Text], labels: Sequence[Label]) -> bool:
    """Tells whether the texts are exactly these labels, such as the cells in the header of a table."""
    if len(texts) != len(labels):
        return False
    pairs = zip(texts, labels, strict=True)
    return all(label.is_known(text.text) for text, label in pairs)


def tells_of_return(text: str) -> bool:
    """Tells whether a text says that a payment came back, did not go through or was converted.

    A line can end behind a word or, if the word is too long, inside it.
    """
    versions = (text.replace("\n", " "), text.replace("\n", ""))
    return any(map(RETURNED.search, versions))
