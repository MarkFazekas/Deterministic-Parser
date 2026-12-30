"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder."""

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "INVOICE")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Invoice number:")
ORIGINAL = LANGUAGES.label("mark of the original", "Original")
PAGE = LANGUAGES.label("page number", "Page")

SELLER = LANGUAGES.label("seller", "Issuer of the invoice:")
ACCOUNT = LANGUAGES.label("bank account of the seller", "Bank account number:")
# These two are the same in many languages, so they do not tell the language.
SWIFT = LANGUAGES.label("SWIFT code", "SWIFT:")
IBAN = LANGUAGES.label("IBAN", "IBAN:")
TAX_NUMBER = LANGUAGES.label("tax number of the seller", "Tax authority number:")
GROUP_TAX_NUMBER = LANGUAGES.label("tax number of the group", "Group identification no.:")
EU_TAX_NUMBER = LANGUAGES.label("EU tax number of the seller", "EU tax identification no.:")

ISSUE_DATE = LANGUAGES.label("issue date", "Date of invoice:")
SUPPLY_DATE = LANGUAGES.label("supply date", "Date of supply:")
DUE_DATE = LANGUAGES.label("due date", "Payment deadline:")
PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method:")
CURRENCY = LANGUAGES.label("currency", "Currency:")
ORDER_NUMBER = LANGUAGES.label("order number", "Order number:")
AGREEMENT_NUMBER = LANGUAGES.label("agreement number", "Agreement identifier:")
IDENTIFIER = LANGUAGES.label("identifier", "Identifier:")
CONTRACT_NUMBER = LANGUAGES.label("contract number", "Customer contract no.:")

MAILING = LANGUAGES.label("mailing address", "Mailing address:")
SITE = LANGUAGES.label("site of the buyer", "Name and address of site:")
BUYER = LANGUAGES.label("buyer", "Buyer name, registered seat:")
BUYER_CODE = LANGUAGES.label("code of the buyer", "Buyer code:")
BUYER_TAX_NUMBER = LANGUAGES.label("tax number of the buyer", "Buyer tax authority number:")

TARIFF = LANGUAGES.label("tariff number", "Tariff no.")
ARTICLE = LANGUAGES.label("article number", "Article no.")
DESCRIPTION = LANGUAGES.label("description", "Description")
# The items and the totals have it.
VAT_RATE = LANGUAGES.label("VAT rate", "VAT%")
UNIT = LANGUAGES.label("unit", "Un.")
QUANTITY = LANGUAGES.label("quantity", "Quantity")
UNIT_PRICE = LANGUAGES.label("unit price", "Unit price")
NET = LANGUAGES.label("net amount of an item", "Net price")
DISCOUNT = LANGUAGES.label("discount of an item", "Discount")
SURCHARGE = LANGUAGES.label("surcharge of an item", "Surcharge")
VAT_BASE = LANGUAGES.label("tax base of an item", "VAT base")
VAT = LANGUAGES.label("VAT of an item", "VAT content")
# The items and the post offices have it.
GROSS = LANGUAGES.label("gross amount", "Gross")

RATE_NET = LANGUAGES.label("net amount of a rate", "BASE")
RATE_DISCOUNT = LANGUAGES.label("discount of a rate", "DISCOUNT")
RATE_SURCHARGE = LANGUAGES.label("surcharge of a rate", "SURCHARGE")
RATE_BASE = LANGUAGES.label("tax base of a rate", "TAXABLE")
RATE_VAT = LANGUAGES.label("VAT of a rate", "VAT DUE")
# Some documents print both without a gap.
RATE_BASE_AND_VAT = LANGUAGES.label("tax base and VAT of a rate", "TAXABLE VAT DUE")
# The header of the last column, and the last row of two tables.
TOTAL = LANGUAGES.label("total", "TOTAL", "Total")
GRAND_TOTAL = LANGUAGES.label("grand total", "INVOICE GRAND TOTAL")

OFFICES = LANGUAGES.label("title of the post offices", "Informational data")
DETAILS = LANGUAGES.label(
    "title of the days", "Informational data in detail (net value without the discount and the fuel surcharge)"
)
OFFICE_AGREEMENT = LANGUAGES.label("agreement of a post office", "Agreement identifier")
OFFICE = LANGUAGES.label("post office", "Post office")
PERIOD_START = LANGUAGES.label("start of the period", "Inv. period start")
PERIOD_END = LANGUAGES.label("end of the period", "Inv. period end")
OFFICE_NET = LANGUAGES.label("net amount of a post office", "Net")
REDUCED_NET = LANGUAGES.label("net amount less the discount", "Less disc. net")
REDUCED_GROSS = LANGUAGES.label("gross amount less the discount", "Less disc. gross")
OWN_CODE = LANGUAGES.label("identifier that the buyer gave", "Buyer's own identifier")
OWN_NAME = LANGUAGES.label("name that the buyer gave", "Buyer's own name for it")
DAY = LANGUAGES.label("day", "Posting day date")
DAY_NET = LANGUAGES.label("net amount of a day", "Day's value")

LABELS = tuple(LANGUAGES.labels)
# A sentence can have these, but no name or address has them. The others are usual words.
SENTENCE_LABELS = (
    *(INVOICE_NUMBER, SELLER, ACCOUNT, TAX_NUMBER, GROUP_TAX_NUMBER, EU_TAX_NUMBER),
    *(ISSUE_DATE, SUPPLY_DATE, DUE_DATE, PAYMENT_METHOD, ORDER_NUMBER, AGREEMENT_NUMBER, CONTRACT_NUMBER),
    *(MAILING, SITE, BUYER, BUYER_CODE, BUYER_TAX_NUMBER),
)
# Nobody writes these into a name or an address. The total stands in no sentence either.
CLEAR_LABELS = (*SENTENCE_LABELS, GRAND_TOTAL)
