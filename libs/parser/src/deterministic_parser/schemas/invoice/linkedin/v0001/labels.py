"""The labels of the layout, which are only known in English.

Every label but that of the amount can be missing, and most of them have a neighbour of the same kind: another wording
could be another date, number or amount. So all of them need their known wording.
"""

from deterministic_parser.schema import Label

TITLE = Label("title", "Tax Invoice")
TITLE_WITH_SELLER = Label("title with the seller", "Tax Invoice from")
EFFECTIVE_DATE = Label("effective date", "Effective Date")
TRANSACTION_ID = Label("transaction ID", "Transaction ID")
INVOICE_NUMBER = Label("invoice number", "Invoice Number")
EMAIL = Label("email address of the buyer", "Purchaser Email")
AMOUNT = Label("amount", "Amount")
TRANSACTION_DATE = Label("transaction date", "Transaction Date")
FREQUENCY = Label("billing frequency", "Billing Frequency")
PAYMENT_METHOD = Label("payment method", "Payment Method")
BUYER = Label("buyer", "Billed To")
BUYER_TAX_ID = Label("tax ID of the buyer", "Customer Tax ID")
SUMMARY = Label("summary", "Summary")
ITEM = Label("item", "Item")
DESCRIPTION = Label("description", "Description")
RATE = Label("rate", "Rate")
QUANTITY = Label("quantity", "Quantity")
PRICE = Label("price", "Price")
SUBTOTAL = Label("subtotal", "Subtotal:")
# Both the VAT numbers and the row of the totals have it.
VAT = Label("VAT", "VAT:")
TOTAL = Label("total", "Total:")
PAYMENT = Label("payment", "Payment:")
BALANCE = Label("balance", "Balance:")

HEADERS = (ITEM, DESCRIPTION, RATE, QUANTITY, PRICE)
# Nobody writes these in a name or an address.
CLEAR_LABELS = (
    EFFECTIVE_DATE,
    TRANSACTION_ID,
    INVOICE_NUMBER,
    EMAIL,
    TRANSACTION_DATE,
    FREQUENCY,
    PAYMENT_METHOD,
    BUYER,
    BUYER_TAX_ID,
)
LABELS = (
    TITLE,
    TITLE_WITH_SELLER,
    *CLEAR_LABELS,
    AMOUNT,
    SUMMARY,
    *HEADERS,
    SUBTOTAL,
    VAT,
    TOTAL,
    PAYMENT,
    BALANCE,
)
