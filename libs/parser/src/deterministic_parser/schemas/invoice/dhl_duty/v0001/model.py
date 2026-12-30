"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A service of the carrier."""

    name: str
    quantity: Decimal
    # Without the VAT, as every amount but the gross one.
    unit_price: Decimal
    net: Decimal
    # In percent.
    vat_rate: Decimal
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """A row of the VAT breakdown. The last one is that of the public charges, which are no part of the items."""

    code: str | None = None
    name: str | None = None
    # In percent.
    rate: Decimal
    base: Decimal
    vat: Decimal


class DhlDutyData(Invoice):
    """The data of an invoice for the services of a carrier, and for the public charges that it paid for the buyer."""

    # The amount payable: the gross total of the invoice and the public charges.
    total: Decimal
    # As it is printed.
    title: str
    # It is empty if the title is not a known one.
    kind: Literal["invoice"] | None = None
    seller_name: str | None = None
    seller_tax_number: str | None = None
    seller_address: str | None = None
    seller_website: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    # The code of the buyer at the carrier.
    partner_code: str | None = None
    waybill_number: str | None = None
    sender_iata_code: str | None = None
    consignee_iata_code: str | None = None
    # That of the customs declaration.
    identification_number: str | None = None
    supply_date: date | None = None
    # The consignee of the shipment.
    consignee_name: str | None = None
    consignee_address: str | None = None
    items: tuple[Item, ...] = ()
    # The totals of the invoice itself, without the public charges.
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    vat_rates: tuple[VatRate, ...] = ()
    duty: Decimal
    import_vat: Decimal
    # Its row has only the waybill number as its name. It is always zero, so nothing tells what it is.
    waybill_charge: Decimal
    public_charges_total: Decimal
    remarks: str | None = None
    payment_method: str | None = None
