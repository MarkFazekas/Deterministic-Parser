"""The labels of the layout. Each is printed twice: in English, and behind or below that in a second wording.

The English wording says what a label means. The second one is that of the samples, which is English too, or one of the
`.po` files in this folder. `reader.py` decides what happens to it.
"""

from typing import NamedTuple

from deterministic_parser.schema import Label
from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)


class Pair(NamedTuple):
    """A label in its two wordings."""

    first: Label
    second: Label


def _pair(role: str, first: str, second: str) -> Pair:
    second_label = LANGUAGES.label(f"{role}, second wording", second)
    return Pair(Label(role, first), second_label)


TITLE = _pair("title of an invoice", "Invoice", "/ e-Invoice")
ISSUER = _pair("issuer", "Issuer", "/ Seller")
PAYMENT = _pair("payment information", "Payment Information", "/ Details of payment")
CUSTOMER = _pair("customer", "Customer", "/ Buyer")
TAX_NUMBER = _pair(
    "tax number of the customer",
    "VAT registration No. / Group identification No.",
    "/ Tax number / Group number",
)
VAT_ID = _pair("EU VAT number of the customer", "EU VAT number", "/ Community tax ID")
CUSTOMER_CODE = _pair("code of the customer", "Partner code", "/ Buyer code")
INVOICE_NUMBER = _pair("invoice number", "Invoice No.", "/ Document no.")
ISSUE_DATE = _pair("invoice date", "Invoice date", "/ Issued on")
SUPPLY_DATE = _pair("delivery date", "Delivery date", "/ Date of fulfilment")
DUE_DATE = _pair("due date", "Payment due", "/ Payment deadline")

NAME = _pair("description", "Description", "Item name")
QUANTITY = _pair("quantity", "Quantity", "How many")
UNIT = _pair("unit", "UOM", "Quantity unit")
UNIT_PRICE = _pair("unit price", "Unit price", "Net unit price")
NET = _pair("net amount", "Amount", "Net value")
VAT = _pair("VAT of an item", "VAT", "Tax")
VAT_AMOUNT = _pair("VAT amount", "VAT amount", "Tax value")
GROSS = _pair("gross amount", "Gross amount", "Gross value")
VAT_RATE = _pair("VAT rate", "VAT rate", "Tax rate")
VAT_BASIS = _pair("VAT basis", "VAT basis", "Tax basis")
RATE_GROSS = _pair("gross amount of a rate", "Gross amount", "Invoice value")
SUMS = _pair("sums", "Sum", "/ Altogether")
TOTAL = _pair("total", "Invoice total", "/ Final amount payable")
PROVIDER = _pair("service provider", "Service provider", "/ Contractor")

ITEM_HEADERS = (NAME, QUANTITY, UNIT, UNIT_PRICE, NET, VAT, VAT_AMOUNT, GROSS)
RATE_HEADERS = (VAT_RATE, VAT_BASIS, VAT_AMOUNT, RATE_GROSS)
# In the order in which they are printed.
CUSTOMER_LABELS = (TAX_NUMBER, VAT_ID, CUSTOMER_CODE)
DETAILS = (INVOICE_NUMBER, ISSUE_DATE, SUPPLY_DATE, DUE_DATE)
PAIRS = (
    *(TITLE, ISSUER, PAYMENT, CUSTOMER),
    *CUSTOMER_LABELS,
    *DETAILS,
    *ITEM_HEADERS,
    *(VAT_RATE, VAT_BASIS, RATE_GROSS, SUMS, TOTAL, PROVIDER),
)
LABELS = tuple(label for pair in PAIRS for label in pair)
# A comment can have these in a sentence, but no name or address has them.
SENTENCE_PAIRS = (*CUSTOMER_LABELS, *DETAILS, PAYMENT, PROVIDER)
SENTENCE_LABELS = tuple(label for pair in SENTENCE_PAIRS for label in pair)
# Nobody writes these into a name or an address as a part of it.
CLEAR_LABELS = (*SENTENCE_LABELS, *TOTAL)
