"""The labels of the layout.

They are made with `Languages` although there is no `.po` file yet, because the documents of this layout are in another
language: such a file can be added to this folder without a change of the code.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.languages import Languages

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

LANGUAGES = Languages(__file__)

INVOICE = LANGUAGES.label("title of an invoice", "INVOICE", "e-INVOICE")
CREDIT_NOTE = LANGUAGES.label("title of a credit note", "CANCELLATION INVOICE")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Number:")
ORIGINAL_NUMBER = LANGUAGES.label("number of the original invoice", "Cancelled invoice:")

SELLER = LANGUAGES.label("seller", "Seller:")
BUYER = LANGUAGES.label("buyer", "Buyer:")
TAX_NUMBER = LANGUAGES.label("tax number", "Local tax number:")
REGISTRATION = LANGUAGES.label("registration number", "Registration number:")
VAT_NUMBER = LANGUAGES.label("community VAT number", "Community VAT no.:")
BANK_ACCOUNT = LANGUAGES.label("bank account", "Bank account no.:")
SELLER_NOTE = LANGUAGES.label("note about the seller", "Workers' cooperative", "Hobby maker")

PAYMENT = LANGUAGES.label("payment method", "Payment via:")
SUPPLY_DATE = LANGUAGES.label("supply date", "Delivered:")
ISSUE_DATE = LANGUAGES.label("issue date", "Issued on:")
DUE_DATE = LANGUAGES.label("due date", "Payment due on:")
CURRENCY = LANGUAGES.label("currency", "Currency:")
PERIOD = LANGUAGES.label("supply period", "Supplied in period:")
SETTLEMENT = LANGUAGES.label("settlement note", "Settlement/payment by the period")

ITEM_NAME = LANGUAGES.label("item name", "Item name")
QUANTITY = LANGUAGES.label("quantity", "Quantity")
UNIT = LANGUAGES.label("unit", "Unit of quantity")
UNIT_PRICE = LANGUAGES.label("unit price", "Net unit price / Unit price / Tax base")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT rate")
VAT_VALUE = LANGUAGES.label("VAT value", "VAT value")
NET_AMOUNT = LANGUAGES.label("net amount", "Net amount of row")
GROSS_AMOUNT = LANGUAGES.label("gross amount", "Amount / Amount with VAT")

SUMMARY = LANGUAGES.label("summary", "Invoice summary:")
NET_TOTAL = LANGUAGES.label("net total", "Net invoice value")
VAT_GROUPS = LANGUAGES.label("VAT groups", "VAT rate and VAT value")
VAT_TOTAL = LANGUAGES.label("VAT total", "VAT charged in total")
GROSS_TOTAL = LANGUAGES.label("gross total", "Gross total of the invoice")
PAYABLE = LANGUAGES.label("amount payable", "Amount payable:")

PROGRAM = LANGUAGES.label("billing program", "Made with:")
PAGE_NUMBER = LANGUAGES.label("page number", "Page number:")

# Nobody writes these into a name, an address or the details of an item. The label of the invoice number is not one of
# them, because details can have a "serial number: 5".
CLEAR_LABELS = (
    *(ORIGINAL_NUMBER, SELLER, BUYER, TAX_NUMBER, REGISTRATION, VAT_NUMBER, BANK_ACCOUNT),
    *(PAYMENT, SUPPLY_DATE, ISSUE_DATE, DUE_DATE, CURRENCY, PERIOD, SETTLEMENT),
    *(SUMMARY, NET_TOTAL, VAT_GROUPS, VAT_TOTAL, GROSS_TOTAL, PAYABLE, PAGE_NUMBER),
)
LABELS = (
    *(INVOICE, CREDIT_NOTE, INVOICE_NUMBER),
    *(ITEM_NAME, QUANTITY, UNIT, UNIT_PRICE, VAT_RATE, VAT_VALUE, NET_AMOUNT, GROSS_AMOUNT),
    *(SELLER_NOTE, PROGRAM, *CLEAR_LABELS),
)


def has_label(text: Text) -> bool:
    """Tells whether a text has a label in it, so that nobody can tell whether it is a part of a free text."""
    found = [text.find_words(label, any_case=True) for label in CLEAR_LABELS]
    number = text.find_words(INVOICE_NUMBER, any_case=True)
    # Only at the start of a line.
    if number and number.indexes[0] == text.indexes[0]:
        return True
    return any(found)
