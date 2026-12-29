"""The labels of the layout. Their wordings in other languages are in the `.po` files of this folder."""

from deterministic_parser.schemas.languages import Languages

LANGUAGES = Languages(__file__)

TAX_NUMBER = LANGUAGES.label("tax number of the seller", "Tax number:")
VAT_ID = LANGUAGES.label("VAT ID", "VAT ID", "VAT ID:")
SHOP = LANGUAGES.label("shop", "Payment provider and licensed reseller of")
TITLE = LANGUAGES.label("title", "Invoice")
CANCELLATION = LANGUAGES.label("title of a cancellation", "Cancellation invoice")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Invoice No:", "Invoice NO:")
INVOICE_DATE = LANGUAGES.label("invoice date", "Invoice Date:")
CANCELLED_NUMBER = LANGUAGES.label("number of the cancelled invoice", "Cancellation invoice for invoice no.")
CANCELLED_DATE = LANGUAGES.label("date of the cancelled invoice", "dated")
CUSTOMER_ID = LANGUAGES.label("customer ID", "Customer ID:", "Customer id:")
CUSTOMER_EMAIL = LANGUAGES.label("customer email", "Customer email:")

POSITION = LANGUAGES.label("position", "Pos")
DESCRIPTION = LANGUAGES.label("description", "Description")
QUANTITY = LANGUAGES.label("quantity", "Qty")
NET_PRICE = LANGUAGES.label("net price", "Net unit price")
VAT_RATE = LANGUAGES.label("VAT rate", "Vat %")
GROSS_PRICE = LANGUAGES.label("gross price", "Gross unit price")
ROW_TOTAL = LANGUAGES.label("row total", "Total gross")

TOTAL = LANGUAGES.label("total", "Total", "Total:")
NET_SUM = LANGUAGES.label("net sum", "Subtotal Net")
VAT_SUM = LANGUAGES.label("VAT", "VAT")
VAT_TOTAL = LANGUAGES.label("VAT total", "Vat total")

PAYMENT = LANGUAGES.label("payment details", "Payment details")
UPDATED = LANGUAGES.label("last change of the payment", "time updated")
RECEIVED = LANGUAGES.label("date of the payment", "Received payment:")
TRANSACTION = LANGUAGES.label("transaction ID", "Transaction ID:")
METHOD = LANGUAGES.label("payment method", "Payment method:")
BANK = LANGUAGES.label("bank details", "Bank Details:")
RECIPIENT = LANGUAGES.label("recipient", "Recipient:")
IBAN = LANGUAGES.label("IBAN", "IBAN")
BIC = LANGUAGES.label("BIC", "BIC")
STATUS = LANGUAGES.label("payment status", "Payment status:")

LABELS = (
    *(TAX_NUMBER, VAT_ID, SHOP, TITLE, CANCELLATION, INVOICE_NUMBER, INVOICE_DATE, CANCELLED_NUMBER, CANCELLED_DATE),
    *(CUSTOMER_ID, CUSTOMER_EMAIL),
    *(POSITION, DESCRIPTION, QUANTITY, NET_PRICE, VAT_RATE, GROSS_PRICE, ROW_TOTAL),
    *(TOTAL, NET_SUM, VAT_SUM, VAT_TOTAL),
    *(PAYMENT, UPDATED, RECEIVED, TRANSACTION, METHOD, BANK, RECIPIENT, IBAN, BIC, STATUS),
)
# Those that stand on a line above the table, with other text behind them.
INLINE_LABELS = (
    *(TAX_NUMBER, VAT_ID, SHOP, INVOICE_NUMBER, INVOICE_DATE),
    *(CANCELLED_NUMBER, CUSTOMER_ID, CUSTOMER_EMAIL),
)
# Those that stand beside a text on the payment page, or in front of it.
PAYMENT_LABELS = (
    *(RECEIVED, TRANSACTION, METHOD, BANK, RECIPIENT, IBAN, BIC, STATUS),
    *(CUSTOMER_ID, CUSTOMER_EMAIL, INVOICE_NUMBER, INVOICE_DATE),
)
