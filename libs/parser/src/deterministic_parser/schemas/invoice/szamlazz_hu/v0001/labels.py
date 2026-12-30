"""The labels of the layout. Their wordings in other languages belong into `.po` files in this folder.

A title has no number here: "INVOICE BASED ON PROFORMA" stands for "INVOICE BASED ON PROFORMA P-1".
"""

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "INVOICE", "ELECTRONIC INVOICE")
AFTER_PROFORMA = LANGUAGES.label("title of an invoice after a proforma", "INVOICE BASED ON PROFORMA")
PROFORMA = LANGUAGES.label("title of a proforma", "PROFORMA")
CREDIT_NOTE = LANGUAGES.label("title of a credit note", "CREDIT NOTE")
ADVANCE_INVOICE = LANGUAGES.label("title of an advance invoice", "ADVANCE INVOICE")
FINAL_INVOICE = LANGUAGES.label("title of a final invoice", "FINAL INVOICE")

ELECTRONIC = LANGUAGES.label("sentence of an electronic document", "This is an electronic invoice.")
INVOICE_NUMBER = LANGUAGES.label("number of the document", "Number:")
TAX_NUMBER = LANGUAGES.label("tax number", "Tax number:")
PHONE = LANGUAGES.label("phone", "Phone:")
MAIL = LANGUAGES.label("mailing address", "Mail to:")
BANK_NAME = LANGUAGES.label("bank name", "Bank name:")
ACCOUNT = LANGUAGES.label("account number", "Account number:")
BUYER = LANGUAGES.label("buyer", "BUYER:")

PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method:")
ORDER_NUMBER = LANGUAGES.label("order number", "Order number:")
SUPPLY_DATE = LANGUAGES.label("date of supply", "Date of supply:")
ISSUE_DATE = LANGUAGES.label("date of issue", "Date of issue:")
DUE_DATE = LANGUAGES.label("due date", "Payment due:")

NAME = LANGUAGES.label("description", "Description")
QUANTITY = LANGUAGES.label("quantity", "Qty.")
UNIT_PRICE = LANGUAGES.label("unit price", "Unit price")
NET_PRICE = LANGUAGES.label("net price", "Net price")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT")
VAT_VALUE = LANGUAGES.label("VAT value", "VAT value")
GROSS_PRICE = LANGUAGES.label("gross price", "Gross price")
CONTINUED = LANGUAGES.label("sentence below a table that goes on", "(continued on the next page)")

SUMS = LANGUAGES.label("sums", "Total:")
# The rate stands before the colon.
RATE_LINE = LANGUAGES.label("VAT of a rate", "VAT:")
TOTAL = LANGUAGES.label("total", "Total:")
UNSIGNED = LANGUAGES.label("sentence about the signature", "The invoice is valid without signature and stamp!")
UNSIGNED_PROFORMA = LANGUAGES.label(
    "sentence about the signature of a proforma",
    "The proforma is valid without signature and stamp!",
)
PAGE = LANGUAGES.label("page number", "Page")

TITLES = (INVOICE, AFTER_PROFORMA, PROFORMA, CREDIT_NOTE, ADVANCE_INVOICE, FINAL_INVOICE)
HEADERS = (NAME, QUANTITY, UNIT_PRICE, NET_PRICE, VAT_RATE, VAT_VALUE, GROSS_PRICE)
# In the order in which they are printed.
DETAILS = (PAYMENT_METHOD, ORDER_NUMBER, SUPPLY_DATE, ISSUE_DATE, DUE_DATE)
LABELS = (
    *TITLES,
    *(ELECTRONIC, INVOICE_NUMBER, TAX_NUMBER, PHONE, MAIL, BANK_NAME, ACCOUNT, BUYER),
    *DETAILS,
    *HEADERS,
    *(CONTINUED, SUMS, TOTAL, RATE_LINE, UNSIGNED, UNSIGNED_PROFORMA, PAGE),
)
# Nobody writes these into a name or an address as a part of it, but a comment can have them in a sentence.
CLEAR_LABELS = (*DETAILS, BUYER, BANK_NAME, ACCOUNT)
