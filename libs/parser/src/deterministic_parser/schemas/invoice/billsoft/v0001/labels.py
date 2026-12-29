"""The labels of the layout.

They are made with `Languages` although there is no `.po` file yet, because the documents of this layout are in another
language: such a file can be added to this folder without a change of the code.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "Invoice")
PROFORMA = LANGUAGES.label("title of a proforma", "Proforma")
CERTIFIED = LANGUAGES.label("certified copy", "Certified copy, identical to the original in every way")

SELLER = LANGUAGES.label("seller", "Document issuer")
BUYER = LANGUAGES.label("buyer", "Customer")
TAX_NUMBER = LANGUAGES.label("tax number", "Tax number:")
BANK_ACCOUNT = LANGUAGES.label("bank account", "Bank account number:")
EMAIL = LANGUAGES.label("e-mail address", "E-mail:")

PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment method")
ISSUE_DATE = LANGUAGES.label("issue date", "Issued")
SUPPLY_DATE = LANGUAGES.label("supply date", "Supplied")
DUE_DATE = LANGUAGES.label("due date", "Due date")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "NUMBER")

QUANTITY = LANGUAGES.label("quantity", "Quantity")
DISCOUNT = LANGUAGES.label("discount", "Disc. %")
UNIT_PRICE = LANGUAGES.label("unit price", "Unit price")
NET = LANGUAGES.label("net amount", "Net")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT %")
VAT = LANGUAGES.label("VAT amount", "VAT")
GROSS = LANGUAGES.label("gross amount", "Gross")
CLASSIFICATION = LANGUAGES.label("classification", "Goods / service:")

TOTAL = LANGUAGES.label("total", "Total")
PAYABLE = LANGUAGES.label("amount payable", "Total amount payable:")
IN_WORDS = LANGUAGES.label("total in words", "say")
# Without the number of the proforma between them.
BASED_ON_PROFORMA = LANGUAGES.label("proforma of an invoice", "Based on proforma. This invoice needs no payment!")

# Without the number of the copy and the number of the copies.
FIRST_COPY = LANGUAGES.label("first copy", "Copy, issued in copies", "Copy, issued in copy")
OTHER_COPY = LANGUAGES.label("other copy", "Copy (duplicate), issued in copies")

TERMS = (PAYMENT_METHOD, ISSUE_DATE, SUPPLY_DATE, DUE_DATE, INVOICE_NUMBER)
COLUMNS = (QUANTITY, DISCOUNT, UNIT_PRICE, NET, VAT_RATE, VAT, GROSS)
SUMMARY_COLUMNS = (VAT_RATE, NET, VAT, GROSS)
# Nobody writes these into a name, an address or the text of an item. The others are usual words.
CLEAR_LABELS = (SELLER, BANK_ACCOUNT, PAYMENT_METHOD, DUE_DATE, PAYABLE, CERTIFIED, BASED_ON_PROFORMA)
OTHER_LABELS = (
    *(CERTIFIED, SELLER, BUYER, TAX_NUMBER, BANK_ACCOUNT, EMAIL, *TERMS, *COLUMNS, CLASSIFICATION),
    *(TOTAL, PAYABLE, IN_WORDS, BASED_ON_PROFORMA, FIRST_COPY, OTHER_COPY),
)
LABELS = (INVOICE, PROFORMA, *OTHER_LABELS)


def has_label(text: Text) -> bool:
    """Tells whether a text has a label in it, so that nobody can tell whether it is a part of a free text."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)
