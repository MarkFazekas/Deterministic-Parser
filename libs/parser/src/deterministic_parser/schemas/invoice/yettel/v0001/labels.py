"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder.

The labels on the first page and at the top of the others have two wordings, such as "Date of bill/Invoice date". The
second one is English in every document and says what the label means. The first one is that of the language of the
document, as are all other labels.
"""

from itertools import chain
from typing import NamedTuple

from deterministic_parser.schema import Label
from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)


class Pair(NamedTuple):
    """A label in its two wordings."""

    first: Label
    english: Label


def _label(role: str, wording: str) -> Label:
    return LANGUAGES.label(role, wording)


def _pair(role: str, first: str, english: str) -> Pair:
    return Pair(_label(role, first), Label(f"{role} in English", english))


TITLE = _pair("title of an invoice", "Bill", "/ Invoice")
APPENDIX = _pair("title of an appendix", "Bill annex", "/ Invoice Appendix")
# Without the digits and the slash of "copy 1 (1/1)".
COPY_NOTE = _label("which copy this is", "Original invoice, copy ()")

SELLER_TAX_NUMBER = _label("tax number of the seller", "Tax administration number:")
BANK_ACCOUNT = _label("bank account", "Bank account:")
CUSTOMER_SERVICE = _label("customer service", "- Customer service:")

PAYER = _pair("payer", "Invoice payer", "/Bill payer")
BUYER = _pair("buyer", "Buyer name, address", "/Customer name, address")
PERIOD = _pair("billing period", "Invoiced period", "/Billing period")
ISSUE_DATE = _pair("issue date", "Date of bill", "/Invoice date")
DUE_DATE = _pair("due date", "Pay no later than", "/Payment due date")
SUPPLY_DATE = _pair("supply date", "Day of supply", "/Fulfillment date")
PAYMENT_METHOD = _pair("payment method", "Way to pay", "/Method of payment")
INVOICE_NUMBER = _pair("invoice number", "Bill number", "/Invoice number")
# Without the name of the seller, which stands in front of both, or "Customer".
CUSTOMER_NUMBER = _pair("customer number", "number", "ID")
BILLING_ID = _pair("billing ID", "Invoicing number", "/Billing ID")

TO_PAY = _label("amount to pay", "To pay")
FEES = _label("fees of the period", "Fees of the period")
SIM_FEES = _label("fees at SIM level", "Fees of services at SIM level")
TELECOM_FEES = _label("fees of telecom services", "Fees of telecom services")
CHANGES = _label("changes of the amount to pay", "Items that change the amount to pay")
NO_CHANGE = _label("no change of the amount to pay", "No item changes the amount to pay")
CODE_HINT = _label("hint at the QR code", "Scan this QR code to pay by bank card online!")
BUYER_TAX_NUMBER = _label("tax number of the buyer", "Your tax number:")
DIRECT_DEBIT = _label("ID for direct debit", "Your ID for direct debit:")

# These have the currency behind them, which is left out.
NET = _label("net amount", "Net amount")
VAT = _label("VAT amount", "VAT amount")
TOTAL = _label("total", "Total")
UNIT_PRICE = _label("unit price", "Net unit price")
VAT_BASE = _label("VAT base", "VAT base")
NON_TELECOM = _label("other services", "Non-telecom services")
CHANGES_COLUMN = _label("changes of a phone number", "Items that change the payment")

MOBILE_NUMBER = _label("phone number", "Mobile number")
TELECOM = _label("telecom services", "Telecom services")
DESCRIPTION = _label("description", "Description")
ITEM_PERIOD = _label("period of an item", "Period")
CALLS = _label("number of calls", "Number of calls pcs")
QUANTITY = _label("quantity", "Invoiced quantity")
UNIT = _label("unit", "Invoiced unit")
VAT_RATE = _label("VAT rate of an item", "VAT rate %")
NO_FEES = _label("no fees", "There are no fees to invoice.")
ALL_FEES = _label("all fees of a phone number", "All fees at SIM level")
# Behind the phone number.
NUMBER_FEES = _label("total of a phone number", "mobile number fees")
# Without the rate in brackets.
ADVANCE_LEFT = _label("rest of an advance", "Advance left")

SUMMARY = _label("summary of the bill", "Bill summary")
SUMMARY_BY_SIM = _label("summary by phone number", "Summary by SIM and by bill")
ALL_NUMBERS = _label("total of all phone numbers", "Fees in total")

SETTLEMENT = _label("settlement", "Settlement information")
SETTLEMENT_DATE = _label("date of a settlement", "Date")
# Without the number.
PREVIOUS_BALANCE = _label("previous balance", "Balance at the last invoice (invoice number: )")
SETTLEMENTS = _label("payments", "Financial settlements")
REMAINING_BALANCE = _label("remaining balance", "Remaining balance")
CURRENT_BALANCE = _label("balance of this invoice", "Balance of this invoice")
CLOSING_BALANCE = _label("closing balance", "Closing balance")
# Without the date.
PAYMENTS_UNTIL = _label("date until which payments count", "Payments received and processed until are listed here.")

VAT_SUMMARY = _label("VAT summary", "VAT summary")
TELECOM_RATES = _label("VAT rates of telecom services", "VAT rates of telecom services")
TAX_RATE = _label("VAT rate", "Tax rate")
# Behind the rate, as in "20% VAT rate".
RATE_NAME = _label("name of a VAT rate", "VAT rate")

_TERMS = (PERIOD, ISSUE_DATE, DUE_DATE, SUPPLY_DATE, PAYMENT_METHOD, INVOICE_NUMBER, BILLING_ID)
_NUMBERS = (SELLER_TAX_NUMBER, BANK_ACCOUNT, CUSTOMER_SERVICE, BUYER_TAX_NUMBER, DIRECT_DEBIT)
_BALANCES = (REMAINING_BALANCE, CURRENT_BALANCE, CLOSING_BALANCE, SETTLEMENTS)


def _list_clear() -> list[str]:
    """Lists the wordings without the slash between two languages and the signs at the end."""
    labels = [*chain.from_iterable(_TERMS), *_NUMBERS, *_BALANCES]
    known = chain.from_iterable(label.wordings for label in labels)
    return [wording.strip("-/: ") for wording in known]


# Nobody writes these into a name, an address or a note. The other labels are usual words or parts of them.
CLEAR = Label("something else", *_list_clear())
_PAIRS = (
    *(TITLE, APPENDIX, PAYER, BUYER, PERIOD, ISSUE_DATE, DUE_DATE, SUPPLY_DATE, PAYMENT_METHOD),
    *(INVOICE_NUMBER, CUSTOMER_NUMBER, BILLING_ID),
)
LABELS = (
    *(pair.first for pair in _PAIRS),
    *(pair.english for pair in _PAIRS),
    *(COPY_NOTE, SELLER_TAX_NUMBER, BANK_ACCOUNT, CUSTOMER_SERVICE),
    *(TO_PAY, FEES, SIM_FEES, TELECOM_FEES, CHANGES, NO_CHANGE, CODE_HINT, BUYER_TAX_NUMBER, DIRECT_DEBIT),
    *(NET, VAT, TOTAL, UNIT_PRICE, VAT_BASE, NON_TELECOM, CHANGES_COLUMN),
    *(MOBILE_NUMBER, TELECOM, DESCRIPTION, ITEM_PERIOD, CALLS, QUANTITY, UNIT, VAT_RATE, NO_FEES),
    *(ALL_FEES, NUMBER_FEES, ADVANCE_LEFT, SUMMARY, SUMMARY_BY_SIM, ALL_NUMBERS),
    *(SETTLEMENT, SETTLEMENT_DATE, PREVIOUS_BALANCE, SETTLEMENTS, REMAINING_BALANCE, CURRENT_BALANCE),
    *(CLOSING_BALANCE, PAYMENTS_UNTIL, VAT_SUMMARY, TELECOM_RATES, TAX_RATE, RATE_NAME),
)
