"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder."""

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "INVOICE")
# Without the number of the page and that of all pages.
COPY = LANGUAGES.label("copy and page number", "Original copy, page")

BUYER = LANGUAGES.label("buyer", "Buyer:")
TAX_NUMBER = LANGUAGES.label("tax number", "Tax number:")
BANK = LANGUAGES.label("bank", "Bank:")
CONTACT = LANGUAGES.label("heading of the contact", "Contact:")
PHONE = LANGUAGES.label("phone of the seller", "Phone:")
EMAIL = LANGUAGES.label("e-mail", "E-mail:")
WEBSITE = LANGUAGES.label("website", "Web:")

# The first one stands above the value, the second one at the top of each page.
CUSTOMER_NUMBER = LANGUAGES.label("customer number", "Customer no.", "Customer number:")
SUPPLY_DATE = LANGUAGES.label("date of supply", "Date of supply")
ISSUE_DATE = LANGUAGES.label("invoice date", "Invoice date")
DUE_DATE = LANGUAGES.label("payment due", "Payment due")
PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Invoice no.")

DESCRIPTION = LANGUAGES.label("description", "Description")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT (%)")
QUANTITY = LANGUAGES.label("quantity", "Quantity")
UNIT_PRICE = LANGUAGES.label("unit price", "Unit price")
# The currency stands behind these two in brackets.
NET = LANGUAGES.label("net amount", "Net value")
GROSS = LANGUAGES.label("gross amount", "Gross value")
# It stands in the header of the table and in each line of the tax summary.
VAT = LANGUAGES.label("VAT amount", "Tax value")

CONTRACT = LANGUAGES.label("contract", "Contract")
PHONE_NUMBER = LANGUAGES.label("phone number of a section", "Phone number:")
SUBTOTAL = LANGUAGES.label("subtotal behind a number", "total")

ROUNDING = LANGUAGES.label("rounding", "Rounding difference")
TOTAL = LANGUAGES.label("totals of the columns", "Total")
NET_TOTAL = LANGUAGES.label("total before tax", "Invoice value before tax")
TAX_SUMMARY = LANGUAGES.label("heading of the tax summary", "Tax summary:")
# Behind the rate.
TAX_BASE = LANGUAGES.label("tax base of a rate", "tax base")
GROSS_TOTAL = LANGUAGES.label("total with tax", "Total invoice value:")
IN_WORDS = LANGUAGES.label("total in words", "that is")
PAYABLE = LANGUAGES.label("amount to pay", "To be paid:")
FOOTNOTE = LANGUAGES.label("footnote", "*Contains intermediated services")

# In the order in which they are printed.
TERMS = (CUSTOMER_NUMBER, SUPPLY_DATE, ISSUE_DATE, DUE_DATE, PAYMENT_METHOD, INVOICE_NUMBER)
COLUMNS = (DESCRIPTION, VAT_RATE, QUANTITY, UNIT_PRICE, NET, VAT, GROSS)
LABELS = tuple(LANGUAGES.labels)
# Many languages have the same words for these, so they do not tell the language of a document.
SHARED_LABELS = (BANK, EMAIL, WEBSITE)
# Nobody writes these into a name or an address.
CLEAR_LABELS = (
    *(BUYER, TAX_NUMBER, CONTACT, CUSTOMER_NUMBER, SUPPLY_DATE, ISSUE_DATE, DUE_DATE, PAYMENT_METHOD, INVOICE_NUMBER),
    *(PHONE_NUMBER, NET_TOTAL, TAX_SUMMARY, GROSS_TOTAL, PAYABLE, FOOTNOTE),
)
