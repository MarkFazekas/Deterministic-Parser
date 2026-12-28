"""The labels of the layout. Their wording is always needed, because a date in another language is not read anyway."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Sequence

    # The field of the output model, and its label.
    NamedLabel = tuple[str, Label]

TITLE = Label("title", "Invoice", "Receipt")
INVOICE_NUMBER = ("invoice_number", Label("invoice number", "Invoice number"))
RECEIPT_NUMBER = ("receipt_number", Label("receipt number", "Receipt number"))
ISSUE_DATE = ("issue_date", Label("issue date", "Date of issue"))
DUE_DATE = ("due_date", Label("due date", "Date due"))
PAYMENT_DATE = ("payment_date", Label("payment date", "Date paid"))
PAYMENT_METHOD = ("payment_method", Label("payment method", "Payment method"))
NUMBERS = (INVOICE_NUMBER, RECEIPT_NUMBER, ISSUE_DATE, DUE_DATE, PAYMENT_DATE, PAYMENT_METHOD)
DATES = frozenset(("issue_date", "due_date", "payment_date"))
BILL_TO = Label("buyer", "Bill to")
SHIP_TO = Label("place of delivery", "Ship to")

DESCRIPTION = Label("description", "Description")
QUANTITY = Label("quantity", "Qty")
UNIT_PRICE = Label("unit price", "Unit price")
TAX_RATE = Label("tax rate of an item", "Tax")
AMOUNT = Label("amount of an item", "Amount")
WITHOUT_TAX = "(excl. tax)"

SUBTOTAL = Label("subtotal", "Subtotal")
TOTAL_WITHOUT_TAX = Label("total without tax", "Total excluding tax")
TOTAL = Label("total", "Total")
AMOUNT_DUE = Label("amount due", "Amount due")
AMOUNT_PAID = Label("amount paid", "Amount paid")
REVERSE_CHARGE = "Tax to be paid on reverse charge basis"

BANK_DETAILS = (
    ("bank_account_holder", Label("account holder", "Account holder")),
    ("bank_name", Label("name of the bank", "Bank name")),
    ("bank_routing_number", Label("routing number", "Routing number")),
    ("bank_account_number", Label("account number", "Account number")),
    ("bank_swift_code", Label("SWIFT code", "SWIFT code")),
    ("bank_reference", Label("payment reference", "Reference")),
)
PAYMENT_HISTORY = Label("payment history", "Payment history")
DATE_COLUMN = Label("date of a payment", "Date")

LABELS = (
    TITLE,
    *(label for _, label in NUMBERS),
    BILL_TO,
    SHIP_TO,
    DESCRIPTION,
    AMOUNT,
    QUANTITY,
    TAX_RATE,
    UNIT_PRICE,
    SUBTOTAL,
    TOTAL_WITHOUT_TAX,
    TOTAL,
    AMOUNT_DUE,
    AMOUNT_PAID,
    *(label for _, label in BANK_DETAILS),
    PAYMENT_HISTORY,
    DATE_COLUMN,
)


class Kind(NamedTuple):
    """An invoice or a receipt, whose labels differ."""

    name: str
    title: str
    # In the order in which they are printed.
    numbers: Sequence[NamedLabel]
    # The one that the footer of each page repeats.
    footer_number: str
    # The last row of the totals, and what the headline says about it.
    amount: NamedLabel
    date: str
    headline: str


INVOICE = Kind(
    name="invoice",
    title="Invoice",
    numbers=(INVOICE_NUMBER, ISSUE_DATE, DUE_DATE),
    footer_number="invoice_number",
    amount=("amount_due", AMOUNT_DUE),
    date="due_date",
    headline="due",
)
RECEIPT = Kind(
    name="receipt",
    title="Receipt",
    numbers=(INVOICE_NUMBER, RECEIPT_NUMBER, PAYMENT_DATE, PAYMENT_METHOD),
    footer_number="receipt_number",
    amount=("amount_paid", AMOUNT_PAID),
    date="payment_date",
    headline="paid on",
)
KINDS = (INVOICE, RECEIPT)
