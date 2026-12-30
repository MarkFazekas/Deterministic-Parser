"""The labels of the layout. Their wordings in other languages belong into `.po` files in this folder."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.parties import SellerLabels
from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "ELECTRONIC INVOICE")
PROFORMA = LANGUAGES.label("title of a proforma", "PROFORMA")

SELLER = LANGUAGES.label("seller", "SELLER")
BUYER = LANGUAGES.label("buyer", "BUYER")
TAX_NUMBER = LANGUAGES.label("tax number", "VAT ID:")
REGISTRATION_NUMBER = LANGUAGES.label("registration number", "COMPANY REGISTRATION NUMBER:")
EU_TAX_NUMBER = LANGUAGES.label("EU tax number", "EU VAT ID:")
ACCOUNT = LANGUAGES.label("account number", "BANK ACCOUNT NO.:")
IBAN = LANGUAGES.label("IBAN", "IBAN:")
BANK_NAME = LANGUAGES.label("bank name", "BANK:")
SWIFT = LANGUAGES.label("SWIFT code", "SWIFT/BIC:")

ISSUE_DATE = LANGUAGES.label("date of issue", "ISSUE DATE:")
PROFORMA_DATE = LANGUAGES.label("date of issue of a proforma", "PROFORMA DATE:")
SUPPLY_DATE = LANGUAGES.label("date of supply", "FULFILLMENT DATE:")
DUE_DATE = LANGUAGES.label("due date", "DUE DATE:")
PAYMENT_METHOD = LANGUAGES.label("payment method", "PAYMENT METHOD:")

NAME = LANGUAGES.label("description", "DESCRIPTION")
QUANTITY = LANGUAGES.label("quantity", "QUANTITY")
UNIT_PRICE = LANGUAGES.label("unit price", "NET UNIT PRICE")
NET_PRICE = LANGUAGES.label("net price", "NET LINE TOTAL")
VAT_RATE = LANGUAGES.label("VAT rate", "VAT")
GROSS_PRICE = LANGUAGES.label("gross price", "GROSS LINE TOTAL")

NET_TOTAL = LANGUAGES.label("net total", "NET TOTAL:")
# The rate or the code stands before it.
RATE_LINE = LANGUAGES.label("VAT of a rate", "VAT:")
TOTAL = LANGUAGES.label("total", "TOTAL DUE:")

COMMENT = LANGUAGES.label("comment", "COMMENT")
# Not one of `LABELS`: a text that starts with this word, such as "Paid by:", does not tell the language.
PAID = LANGUAGES.label("stamp of a paid invoice", "PAID")
PAGE = LANGUAGES.label("page number", "PAGE")

TITLES = (INVOICE, PROFORMA)
HEADERS = (NAME, QUANTITY, UNIT_PRICE, NET_PRICE, VAT_RATE, GROSS_PRICE)
PARTY_LABELS = SellerLabels(TAX_NUMBER, REGISTRATION_NUMBER, EU_TAX_NUMBER, ACCOUNT, BANK_NAME, IBAN, SWIFT)
DETAILS = (ISSUE_DATE, PROFORMA_DATE, SUPPLY_DATE, DUE_DATE, PAYMENT_METHOD)
LABELS = (
    *TITLES,
    *(SELLER, BUYER),
    *PARTY_LABELS,
    *DETAILS,
    *HEADERS,
    *(NET_TOTAL, RATE_LINE, TOTAL, COMMENT, PAGE),
)
# Many languages have a word that starts like these.
SHARED_WORDS = (PROFORMA, COMMENT)
# The name of a bank and a payment method have none of these in them, with or without a colon.
SEPARATE_LABELS = (
    *(SELLER, BUYER, TOTAL, NET_TOTAL, COMMENT),
    *DETAILS,
    *(ACCOUNT, TAX_NUMBER, REGISTRATION_NUMBER, EU_TAX_NUMBER, IBAN, SWIFT),
)
# Nobody writes these into a name or an address as a part of it.
CLEAR_LABELS = (*DETAILS, ACCOUNT, REGISTRATION_NUMBER)
# A comment can name the number of a licence, whose label may end with the words of the other registration.
CLEAR_IN_COMMENT = (*DETAILS, ACCOUNT)
OTHER_LABELS = tuple(label for label in LABELS if label != REGISTRATION_NUMBER)


def is_shared(text: Text) -> bool:
    """Tells whether a text starts with a word that many languages have, and is no longer label that is known."""
    wordings = [re.escape(wording) for label in SHARED_WORDS for wording in label.wordings]
    starts = "|".join(wordings)
    has_start = text.search(rf"^(?:{starts})(?!\w)") is not None
    return has_start and not PROFORMA_DATE.is_known(text.text)
