"""The data of the invoices of elopage."""

from datetime import date, time  # noqa: TC003 -- Pydantic needs them at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Adjustment(BaseModel):
    """A row without a number, which belongs to the item above it, such as a discount."""

    description: str
    quantity: Decimal
    net_unit_price: Decimal
    # In percent.
    vat_rate: Decimal
    # One or two stars, which refer to the notes about the VAT.
    vat_mark: str | None = None
    gross_unit_price: Decimal
    gross_amount: Decimal
    # The small line below the row, such as the kind of the product and its performance period.
    details: str | None = None


class Item(Adjustment):
    """A row with a number."""

    position: int
    adjustments: tuple[Adjustment, ...] = ()


class SellerVatId(BaseModel):
    """The seller can have a VAT ID in several countries."""

    vat_id: str | None = None


class VatRate(BaseModel):
    """The sums for one VAT rate."""

    rate: Decimal
    net: Decimal
    vat: Decimal


class ElopageData(Invoice):
    """The data of an invoice. Amounts keep their printed sign, so those of a cancellation are negative."""

    total: Decimal
    # As it is printed at the total, such as "€".
    currency_symbol: str
    # As it is printed, such as "Invoice" or "Cancellation invoice".
    title: str
    # The one for whom the seller sells.
    shop: str | None = None
    # The layout has no labels for the lines of the two addresses.
    seller: str | None = None
    seller_tax_number: str | None = None
    seller_vat_ids: tuple[SellerVatId, ...] = ()
    buyer: str | None = None
    buyer_vat_id: str | None = None
    cancelled_invoice_number: str | None = None
    cancelled_invoice_date: date | None = None
    customer_id: str | None = None
    customer_email: str | None = None
    items: tuple[Item, ...] = ()
    net_total: Decimal
    vat_total: Decimal
    vat_rates: tuple[VatRate, ...]
    payment_received_on: date | None = None
    transaction_id: str | None = None
    payment_method: str | None = None
    bank_recipient: str | None = None
    bank_iban: str | None = None
    bank_bic: str | None = None
    payment_status: str | None = None
    payment_updated_on: date | None = None
    payment_updated_at: time | None = None
