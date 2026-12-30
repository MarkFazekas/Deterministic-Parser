"""The labels of the layout. Their wordings in other languages stand in `.po` files in this folder."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.languages import Languages
from deterministic_parser.schemas.status_words import StatusWords

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Label

LANGUAGES = Languages(__file__)
STATUS = StatusWords(LANGUAGES)

INVOICE = LANGUAGES.label("title of an invoice", "Invoice")
BUYER = LANGUAGES.label("buyer", "Consignee contact :")
BUYER_TAX_NUMBER = LANGUAGES.label("tax number of the buyer", "Tax number:")
PARTNER_CODE = LANGUAGES.label("partner code", "Partner code")
INVOICE_NUMBER = LANGUAGES.label("invoice number", "Invoice number")
WAYBILL_NUMBER = LANGUAGES.label("waybill number", "Waybill number")
ISSUE_DATE = LANGUAGES.label("issue date", "Date")
DUE_DATE = LANGUAGES.label("due date", "Due date")

SHIPMENT = LANGUAGES.label("title of the shipment", "Shipment details")
SENDER_CODE = LANGUAGES.label("IATA code of the sender", "Sender IATA code:")
CONSIGNEE_CODE = LANGUAGES.label("IATA code of the consignee", "Consignee IATA code:")
CONSIGNEE = LANGUAGES.label("consignee", "Consignee:")
SHIPMENT_CONTENTS = LANGUAGES.label("contents of the shipment", "Contents:")
IDENTIFICATION_NUMBER = LANGUAGES.label("identification number", "Identification number:")
SUPPLY_DATE = LANGUAGES.label("supply date", "Date of supply:")

# Without the number of the invoice behind it.
BILLING = LANGUAGES.label("title of the items", "Billing details")
NAME = LANGUAGES.label("name of an item", "Name of charge")
QUANTITY = LANGUAGES.label("quantity", "Unit")
UNIT_PRICE = LANGUAGES.label("unit price", "Net amount")
NET = LANGUAGES.label("net amount", "Net total")
# The items and the breakdown have both.
VAT_RATE = LANGUAGES.label("VAT rate", "VAT %")
VAT = LANGUAGES.label("VAT amount", "VAT")
GROSS = LANGUAGES.label("gross amount", "Gross amount")
TOTAL = LANGUAGES.label("total of the items", "Total:")

BREAKDOWN = LANGUAGES.label("title of the VAT breakdown", "VAT breakdown")
CODE = LANGUAGES.label("VAT code", "Code")
CODE_NAME = LANGUAGES.label("name of a VAT code", "Name of code")
BASE = LANGUAGES.label("tax base", "Total tax base")
VAT_TOTAL = LANGUAGES.label("total VAT", "Total VAT")

PUBLIC_CHARGES = LANGUAGES.label("title of the public charges", "Public charges notice")
CHARGE = LANGUAGES.label("name of a public charge", "Public charge details")
AMOUNT = LANGUAGES.label("amount of a public charge", "Amount")
# Both without the identification number behind them.
DUTY = LANGUAGES.label("duty", "Duty charges for identification number")
IMPORT_VAT = LANGUAGES.label("import VAT", "VAT charges for identification number")
PUBLIC_TOTAL = LANGUAGES.label("total of the public charges", "Total public charges")
OWN_TOTAL = LANGUAGES.label("total of the invoice itself", "Other charges payable by this invoice")
PAYABLE = LANGUAGES.label("total payable", "Total payable")

REMARKS = LANGUAGES.label("remarks", "Remarks")
PAYMENT_METHOD = LANGUAGES.label("payment method", "Payment terms:")
# Without the currency behind it.
AMOUNT_PAYABLE = LANGUAGES.label("amount payable", "Amount payable:")

LABELS = tuple(LANGUAGES.labels)
# By the names of the places at which they stand.
BY_PLACE: Mapping[str, Label] = MappingProxyType(
    {
        "buyer": BUYER,
        "partner_code": PARTNER_CODE,
        "invoice_number": INVOICE_NUMBER,
        "waybill_number": WAYBILL_NUMBER,
        "issue_date": ISSUE_DATE,
        "due_date": DUE_DATE,
        "shipment": SHIPMENT,
        "sender_iata_code": SENDER_CODE,
        "consignee_iata_code": CONSIGNEE_CODE,
        "contents": SHIPMENT_CONTENTS,
        "identification_number": IDENTIFICATION_NUMBER,
        "supply_date": SUPPLY_DATE,
        "consignee": CONSIGNEE,
        "items name": NAME,
        "items quantity": QUANTITY,
        "items unit_price": UNIT_PRICE,
        "items net": NET,
        "items vat_rate": VAT_RATE,
        "items vat": VAT,
        "items gross": GROSS,
        "totals": TOTAL,
        "breakdown": BREAKDOWN,
        "vat_rates code": CODE,
        "vat_rates name": CODE_NAME,
        "vat_rates rate": VAT_RATE,
        "vat_rates base": BASE,
        "vat_rates vat": VAT,
        "breakdown_vat": VAT_TOTAL,
        "public_charges": PUBLIC_CHARGES,
        "charge": CHARGE,
        "charge_amount": AMOUNT,
        "public_charges_total": PUBLIC_TOTAL,
        "own_total": OWN_TOTAL,
        "charges_total": PAYABLE,
        "remarks": REMARKS,
        "payment_method": PAYMENT_METHOD,
    }
)
# Nobody writes these into a sentence, a name or an address. An amount to pay would change what the document says.
CLEAR_IN_SENTENCES = (PUBLIC_TOTAL, PAYABLE, AMOUNT_PAYABLE)
# A sentence can have these, but no name or address has them.
SENTENCE_LABELS = (
    *(BUYER_TAX_NUMBER, PARTNER_CODE, INVOICE_NUMBER, WAYBILL_NUMBER, DUE_DATE),
    *(SENDER_CODE, CONSIGNEE_CODE, IDENTIFICATION_NUMBER, SUPPLY_DATE, PAYMENT_METHOD),
)
CLEAR_LABELS = (*SENTENCE_LABELS, *CLEAR_IN_SENTENCES)
