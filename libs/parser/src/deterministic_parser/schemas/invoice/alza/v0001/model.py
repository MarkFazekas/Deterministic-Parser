"""The data of the documents of alza."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "credit note"]


class Item(BaseModel):
    """A row of the table. A discount is a row with a negative price."""

    # It is whole, also if it is printed on several lines.
    code: str
    name: str
    quantity: Decimal
    # Without VAT, and rounded: it is the net price divided by the quantity.
    unit_price: Decimal
    net: Decimal
    vat: Decimal
    # In percent.
    vat_rate: Decimal
    # The price with VAT.
    gross: Decimal
    # In months, as it is printed, such as "24" or "24/12".
    warranty: str | None = None


class VatRate(BaseModel):
    """The sums of all rows with the same rate, as they are printed; see `vat_rates_without_sign`."""

    # In percent.
    rate: Decimal
    net: Decimal
    vat: Decimal


class ErasureCode(BaseModel):
    """A code with which the data on a product can be erased."""

    # What is printed before the code, without the colon.
    product: str
    code: str


class Offer(BaseModel):
    """A service that the buyer can still order. It is no part of the invoice."""

    product: str | None = None
    name: str
    price: Decimal
    available_until: date


class AlzaData(Invoice):
    """The data of an invoice or a credit note. Amounts keep their printed sign."""

    currency: str
    # The amount to pay: the sum of the items and the rounding.
    total: Decimal
    # Without the number of the document.
    title: str
    # It is empty if the wording of the title is not known, because the kind decides what the document is worth.
    kind: Kind | None = None
    # What else the document serves as. In an unknown language, it can say anything about the worth of the document.
    subtitle: str | None = None
    supply_date: date | None = None
    received_date: date | None = None
    payment_method: str | None = None
    # Of the invoice that a credit note corrects.
    original_invoice_number: str | None = None
    original_invoice_date: date | None = None
    reference_number: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_registration_number: str | None = None
    seller_tax_number: str | None = None
    seller_vat_number: str | None = None
    seller_website: str | None = None
    seller_contact: str | None = None
    seller_phone: str | None = None
    bank_name: str | None = None
    iban: str | None = None
    # An ISO 4217 code.
    account_currency: str | None = None
    bic: str | None = None
    bank_account: str | None = None
    buyer_name: str | None = None
    # The lines above the postal code.
    buyer_address: str | None = None
    buyer_postal_code: str | None = None
    buyer_city: str | None = None
    buyer_registration_number: str | None = None
    buyer_tax_number: str | None = None
    buyer_vat_number: str | None = None
    buyer_email: str | None = None
    buyer_phone: str | None = None
    items: tuple[Item, ...] = ()
    # The sum of the items with VAT, before the rounding.
    gross_total: Decimal
    # What the rounding to whole tens has added.
    rounding: Decimal
    vat_rates: tuple[VatRate, ...] = ()
    # Whether the VAT rates have the opposite sign of their items, which add up to less than zero. The layout does so on
    # credit notes: it prints no minus there, but one for a rate whose items add up to more than zero.
    vat_rates_without_sign: bool | None = None
    # A sentence about the payment, such as that this is one of several parts.
    payment_note: str | None = None
    erasure_codes: tuple[ErasureCode, ...] = ()
    # One line for each product.
    product_identifiers: str | None = None
    # The sentences below the product identifiers.
    note: str | None = None
    offers: tuple[Offer, ...] = ()
    security_mark: str | None = None
