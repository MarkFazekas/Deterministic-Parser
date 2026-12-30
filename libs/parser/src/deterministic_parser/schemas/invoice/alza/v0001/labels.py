"""The labels of the layout. Their wordings in other languages belong into `.po` files in this folder."""

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "Invoice")
CREDIT_NOTE = LANGUAGES.label("title of a credit note", "Credit note")
SUBTITLE = LANGUAGES.label("other uses of the document", "Warranty card and receipt")

SELLER = LANGUAGES.label("seller", "Seller:")
SELLER_REGISTRATION = LANGUAGES.label("registration number of the seller", "Reg. no.:")
SELLER_TAX = LANGUAGES.label("tax number of the seller", "Tax no.:")
SELLER_VAT = LANGUAGES.label("VAT number of the seller", "Community VAT no.:")
WEBSITE = LANGUAGES.label("website", "Web:")
CONTACT = LANGUAGES.label("contact", "Contact:")
SELLER_PHONE = LANGUAGES.label("phone of the seller", "Phone:")

KIND = LANGUAGES.label("kind of the document", "VAT invoice:")
ISSUE_DATE = LANGUAGES.label("date of issue", "Date of issue:")
SUPPLY_DATE = LANGUAGES.label("date of supply", "Transaction:")
DUE_DATE = LANGUAGES.label("due date", "Payment due:")
RECEIVED_DATE = LANGUAGES.label("date of receipt", "Goods received on")
PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method:")
BANK = LANGUAGES.label("heading of the bank account", "Bank account:")
BANK_NAME = LANGUAGES.label("bank name", "Bank:")
IBAN = LANGUAGES.label("IBAN", "IBAN:")
ACCOUNT_CURRENCY = LANGUAGES.label("currency of the bank account", "Currency:")
BIC = LANGUAGES.label("BIC", "BIC/SWIFT code:")
ACCOUNT = LANGUAGES.label("account number", "Account number:")
ORIGINAL_NUMBER = LANGUAGES.label("number of the original invoice", "Invoice:")
ORIGINAL_DATE = LANGUAGES.label("date of the original invoice", "Original invoice date:")
REFERENCE = LANGUAGES.label("reference number", "Reference no.:")

BUYER = LANGUAGES.label("buyer", "Customer:")
BUYER_REGISTRATION = LANGUAGES.label("registration number of the buyer", "Reg. no.:")
BUYER_TAX = LANGUAGES.label("tax number of the buyer", "Tax no.:")
BUYER_VAT = LANGUAGES.label("VAT number of the buyer", "VAT reg. no.:")
EMAIL = LANGUAGES.label("e-mail", "E-mail:")
PHONE = LANGUAGES.label("phone", "Phone:")

CODE = LANGUAGES.label("code", "Code")
NAME = LANGUAGES.label("description", "Description")
QUANTITY = LANGUAGES.label("quantity", "Qty.")
UNIT_PRICE = LANGUAGES.label("unit price", "Unit price")
NET = LANGUAGES.label("net price", "Excl. VAT")
VAT = LANGUAGES.label("VAT", "VAT")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT%")
GROSS = LANGUAGES.label("gross price", "Price")
WARRANTY = LANGUAGES.label("warranty", "Warr. (m)")

GROSS_TOTAL = LANGUAGES.label("sum of the items", "Total:")
ROUNDING = LANGUAGES.label("rounding", "Rounding:")
TOTAL = LANGUAGES.label("amount to pay", "Total:")
# The currency stands before the colon.
SUMMARY = LANGUAGES.label("heading of the VAT summary", "VAT summary:")
SUMMARY_RATE = LANGUAGES.label("rate in the VAT summary", "VAT rate")
SUMMARY_NET = LANGUAGES.label("tax base in the VAT summary", "Tax base")
SUMMARY_VAT = LANGUAGES.label("VAT in the VAT summary", "VAT")

ERASURE_CODES = LANGUAGES.label("heading of the erasure codes", "Erasure code(s):")
IDENTIFIERS = LANGUAGES.label("heading of the product identifiers", "Product identifier:")
SIGNATURE = LANGUAGES.label("signature of the customer", "Customer signature")
OFFER = LANGUAGES.label("offered service", "Type of service:")
AVAILABLE_UNTIL = LANGUAGES.label("last day of an offer", "Available until")

SECURITY_MARK = LANGUAGES.label("security mark", "Security mark")
PAGE = LANGUAGES.label("page number", "page")
PAGE_OF = LANGUAGES.label("word behind the page number", "of")
PAGE_COUNT = LANGUAGES.label("number of pages", "total:")
PRINTED_BY = LANGUAGES.label("printing program", "Printed by:")

# In the order in which they are printed.
SELLER_DETAILS = (SELLER_REGISTRATION, SELLER_TAX, SELLER_VAT, WEBSITE, CONTACT, SELLER_PHONE)
HEADERS = (CODE, NAME, QUANTITY, UNIT_PRICE, NET, VAT, VAT_RATE, GROSS, WARRANTY)
SUMMARY_HEADERS = (SUMMARY_RATE, SUMMARY_NET, SUMMARY_VAT)
LABELS = tuple(LANGUAGES.labels)
# Many languages have the same words for these, so they do not tell the language of a document.
SHARED_LABELS = (WEBSITE, EMAIL, BANK_NAME)
# Nobody writes these into a name, an address or a sentence as a part of it.
CLEAR_LABELS = (
    *(ISSUE_DATE, DUE_DATE, PAYMENT_METHOD, BANK, ACCOUNT, ORIGINAL_DATE, REFERENCE, BUYER),
    *(SELLER_TAX, SELLER_VAT, SELLER_REGISTRATION, ROUNDING, TOTAL, SUMMARY, IDENTIFIERS, PRINTED_BY),
)
