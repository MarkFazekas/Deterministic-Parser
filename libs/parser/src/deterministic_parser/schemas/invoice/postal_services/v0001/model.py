"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Amounts(BaseModel):
    """The amounts of an item and of a row of the totals."""

    net: Decimal
    discount: Decimal
    surcharge: Decimal
    # The net amount after the discount and the surcharge.
    vat_base: Decimal
    vat: Decimal
    gross: Decimal


class Item(Amounts):
    """An article of the seller."""

    article_number: str | None = None
    description: str | None = None
    unit: str | None = None
    quantity: Decimal
    unit_price: Decimal
    # For how many units the price is, if the item says so. Otherwise, it is for one.
    price_quantity: Decimal | None = None
    # In percent.
    vat_rate: Decimal


class VatRate(Amounts):
    """The amounts of the items with one rate."""

    # In percent.
    rate: Decimal


class Office(BaseModel):
    """What was posted at a post office."""

    agreement_number: str | None = None
    name: str
    period_start: date
    period_end: date
    net: Decimal
    # It can be a little off, because it adds up the VAT of the items before the rounding is settled.
    gross: Decimal
    # Both after the discount.
    reduced_net: Decimal
    reduced_gross: Decimal


class Day(BaseModel):
    """What was posted on a day, without the discount and the surcharge."""

    day: date
    net: Decimal


class OfficeDetails(BaseModel):
    """The days of a post office."""

    agreement_number: str | None = None
    name: str
    days: tuple[Day, ...]


class PostalServicesData(Invoice):
    """The data of an invoice for postal services."""

    # The grand total.
    total: Decimal
    # As it is printed.
    title: str
    # It is empty if the title is not a known one.
    kind: Literal["invoice"] | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_account: str | None = None
    seller_swift: str | None = None
    seller_iban: str | None = None
    seller_tax_number: str | None = None
    # That of the companies with which the seller pays its VAT.
    seller_group_tax_number: str | None = None
    seller_eu_tax_number: str | None = None
    supply_date: date | None = None
    payment_method: str | None = None
    order_number: str | None = None
    agreement_number: str | None = None
    # A code without an explanation.
    identifier: str | None = None
    contract_number: str | None = None
    mailing_name: str | None = None
    mailing_address: str | None = None
    site_name: str | None = None
    site_address: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    # The code of the buyer at the seller.
    buyer_code: str | None = None
    buyer_tax_number: str | None = None
    items: tuple[Item, ...] = ()
    vat_rates: tuple[VatRate, ...] = ()
    net_total: Decimal
    discount_total: Decimal
    surcharge_total: Decimal
    vat_base_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    offices: tuple[Office, ...] = ()
    # The second table of the post offices, in its own order.
    office_details: tuple[OfficeDetails, ...] = ()
    office_details_total: Decimal | None = None
