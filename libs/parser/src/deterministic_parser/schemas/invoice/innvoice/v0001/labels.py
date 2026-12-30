"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "ELECTRONIC INVOICE")
PROFORMA = LANGUAGES.label("title of a proforma", "PROFORMA INVOICE")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Number")

TAX_NUMBER = LANGUAGES.label("tax number", "Tax number:")
EU_TAX_NUMBER = LANGUAGES.label("EU tax number", "EU tax number:")
BANK_ACCOUNT = LANGUAGES.label("bank account", "Bank account number:")

PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method")
ISSUE_DATE = LANGUAGES.label("issue date", "Invoice date")
SUPPLY_DATE = LANGUAGES.label("supply date", "Date of supply")
DUE_DATE = LANGUAGES.label("due date", "Payment due")

DESCRIPTION = LANGUAGES.label("description", "Description")
QUANTITY = LANGUAGES.label("quantity", "Quantity")
UNIT = LANGUAGES.label("unit", "Unit")
UNIT_PRICE = LANGUAGES.label("unit price", "Unit price")
NET = LANGUAGES.label("net amount", "Net value")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT")
VAT = LANGUAGES.label("VAT amount", "VAT value")
GROSS = LANGUAGES.label("gross amount", "Gross value")

TOTAL = LANGUAGES.label("total", "Total")
PAYABLE = LANGUAGES.label("amount payable", "Payable")

# Both without the number.
MADE_FROM_PROFORMA = LANGUAGES.label("proforma of an invoice", "Issued on the basis of proforma .")
PROFORMA_NUMBER = LANGUAGES.label("proforma number", "Proforma:")
PAID = LANGUAGES.label("paid", "PAID!")

# In the order in which the layout prints them.
TERMS = (PAYMENT_METHOD, ISSUE_DATE, SUPPLY_DATE, DUE_DATE)
COLUMNS = (DESCRIPTION, QUANTITY, UNIT, UNIT_PRICE, NET, VAT_RATE, VAT, GROSS)
SUMMARY_COLUMNS = (VAT_RATE, NET, VAT, GROSS)

# Nobody writes these into a name or an address, but a note can have them in a sentence. The others are usual words.
CLEAR_LABELS = (EU_TAX_NUMBER, BANK_ACCOUNT, PAYMENT_METHOD, ISSUE_DATE, SUPPLY_DATE, DUE_DATE)
# Those that are no title and no sentence.
FIELD_LABELS = (
    *(INVOICE_NUMBER, TAX_NUMBER, EU_TAX_NUMBER, BANK_ACCOUNT),
    *(*TERMS, *COLUMNS, TOTAL, PAYABLE),
)
LABELS = (INVOICE, PROFORMA, *FIELD_LABELS, MADE_FROM_PROFORMA, PROFORMA_NUMBER, PAID)


def has_clear_label(text: Text) -> bool:
    """Tells whether a free text has a label anywhere that no such text has by chance."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)
