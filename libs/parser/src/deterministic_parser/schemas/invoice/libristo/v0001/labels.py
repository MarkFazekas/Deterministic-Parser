"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "Invoice")
ORDER = LANGUAGES.label("title of an order", "Order")
ORDER_NUMBER = LANGUAGES.label("order number", "Order number:")
ISSUE_DATE = LANGUAGES.label("issue date", "Date of issue:")
SUPPLY_DATE = LANGUAGES.label("supply date", "Date of supply:")

SELLER = LANGUAGES.label("seller", "Supplier:")
BUYER = LANGUAGES.label("buyer", "Buyer:")
DELIVERY = LANGUAGES.label("delivery address", "Deliver to:")
COMPANY_NUMBER = LANGUAGES.label("company number", "Company no.:")
TAX_NUMBER = LANGUAGES.label("tax number", "Tax no.:")

DESCRIPTION = LANGUAGES.label("description", "Description")
QUANTITY = LANGUAGES.label("quantity", "Qty")
# The items and the summary have it.
VAT_RATE = LANGUAGES.label("VAT rate", "VAT rate")
# Both columns of the items and the total have it.
AMOUNT = LANGUAGES.label("amount without VAT", "Total price without VAT")
SHIPPING = LANGUAGES.label("shipping", "Shipping")
DISCOUNT = LANGUAGES.label("discount", "Discount")
ROUNDING = LANGUAGES.label("rounding", "Rounding")

# Without the currency, which other languages have in the middle.
SUMMARY = LANGUAGES.label("title of the VAT summary", "VAT summary in")
NET = LANGUAGES.label("net amount", "Net")
VAT = LANGUAGES.label("VAT amount", "VAT")
GROSS = LANGUAGES.label("gross amount", "Total price")
PAID = LANGUAGES.label("paid amount", "Paid in advance")
DUE = LANGUAGES.label("amount to pay", "Amount to pay")
# Without the date.
EXCHANGE_RATE = LANGUAGES.label("exchange rate", "Exchange rate on :")
THANKS = LANGUAGES.label("thanks", "Thank you!")

LABELS = tuple(LANGUAGES.labels)
SUMMARY_COLUMNS = (VAT_RATE, NET, VAT, GROSS)
# Nobody writes these into a note, a name or an address. An amount to pay would change what the document says.
CLEAR_IN_NOTE = (AMOUNT, SUMMARY, PAID, DUE)
# A note can have these in a sentence, but no name or address has them.
SENTENCE_LABELS = (ORDER_NUMBER, ISSUE_DATE, SUPPLY_DATE, COMPANY_NUMBER, TAX_NUMBER)
CLEAR_LABELS = (*SENTENCE_LABELS, *CLEAR_IN_NOTE)


def has_clear_label(text: Text) -> bool:
    """Tells whether a free text has a label anywhere that no such text has by chance."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)
