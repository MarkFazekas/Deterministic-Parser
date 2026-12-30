"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder."""

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "INVOICE")
SELLER = LANGUAGES.label("seller", "Supplier:")
BUYER = LANGUAGES.label("buyer", "Customer:")

TAX_NUMBER = LANGUAGES.label("tax number", "Tax number:")
PHONE = LANGUAGES.label("phone number", "Phone number:")
BANK_ACCOUNT = LANGUAGES.label("bank account", "Bank account number:")
IBAN = LANGUAGES.label("IBAN", "IBAN number:")
EMAIL = LANGUAGES.label("e-mail", "E-mail:")
WEBSITE = LANGUAGES.label("web site", "Web:")

PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method")
SUPPLY_DATE = LANGUAGES.label("supply date", "Supply date")
DUE_DATE = LANGUAGES.label("due date", "Invoice due")
ISSUE_DATE = LANGUAGES.label("issue date", "Invoice date")
ACCOUNTING_SUPPLY_DATE = LANGUAGES.label("accounting supply date", "Accounting supply date")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Invoice number")

NAME = LANGUAGES.label("name of an item", "Product / Service description")
IDENTIFIER = LANGUAGES.label("identifier of an item", "Identifier:")
QUANTITY = LANGUAGES.label("quantity", "Quantity")
UNIT = LANGUAGES.label("unit", "Unit")
UNIT_PRICE = LANGUAGES.label("unit price", "Net unit price")
NET = LANGUAGES.label("net amount", "Net value")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT rate")
VAT = LANGUAGES.label("VAT amount", "VAT value")
GROSS = LANGUAGES.label("gross amount", "Gross value")
RATE_TOTAL = LANGUAGES.label("total of a VAT rate", "Sum/Total:")

NET_TOTAL = LANGUAGES.label("net total", "Net invoice value:")
VAT_TOTAL = LANGUAGES.label("VAT total", "VAT value:")
GROSS_TOTAL = LANGUAGES.label("gross total", "Gross invoice value:")
PAYABLE = LANGUAGES.label("amount payable", "Payable:")

LABELS = tuple(LANGUAGES.labels)
# In the order in which the layout prints them.
TERMS = (PAYMENT_METHOD, SUPPLY_DATE, DUE_DATE, ISSUE_DATE, ACCOUNTING_SUPPLY_DATE, INVOICE_NUMBER)
COLUMNS = (NAME, QUANTITY, UNIT, UNIT_PRICE, NET, VAT_RATE, VAT, GROSS)
TOTALS = (NET_TOTAL, VAT_TOTAL, GROSS_TOTAL)
# Other languages have the same words, so they do not tell which one it is.
SHARED_LABELS = (EMAIL, WEBSITE)
# Nobody writes these into a note, a name or an address. An amount to pay in one would change what the document says.
CLEAR_IN_NOTE = (UNIT_PRICE, NET, VAT_RATE, GROSS, RATE_TOTAL, *TOTALS, PAYABLE)
# A note can have these in a sentence, but no name or address has them.
SENTENCE_LABELS = (TAX_NUMBER, BANK_ACCOUNT, IBAN, *TERMS)
CLEAR_LABELS = (*SENTENCE_LABELS, *CLEAR_IN_NOTE)
