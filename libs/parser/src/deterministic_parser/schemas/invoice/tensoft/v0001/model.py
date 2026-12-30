"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """Two or more lines of the table: the description with the identifier, and the numbers below it."""

    name: str
    identifier: str | None = None
    quantity: Decimal
    unit: str | None = None
    # Without the VAT.
    unit_price: Decimal
    net: Decimal
    # In percent.
    vat_rate: Decimal
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The amounts of all items with the same rate."""

    # In percent.
    rate: Decimal
    net: Decimal
    vat: Decimal
    gross: Decimal


class TensoftData(Invoice):
    """The data of an invoice."""

    # The amount payable.
    total: Decimal
    # As it is printed behind the amount payable, such as "Ft". No other amount has one.
    currency_symbol: str
    # As it is printed.
    title: str
    # It is empty if the title is not a known one, because the title decides what the document is worth.
    kind: Literal["invoice"] | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_tax_number: str | None = None
    seller_phone: str | None = None
    bank_account: str | None = None
    iban: str | None = None
    seller_email: str | None = None
    seller_website: str | None = None
    buyer_name: str | None = None
    # The number of the customer, which stands in brackets behind the name.
    buyer_number: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    payment_method: str | None = None
    supply_date: date | None = None
    # The date of supply by the act on accounting. It is the same as the supply date in all originals.
    accounting_supply_date: date | None = None
    items: tuple[Item, ...] = ()
    vat_rates: tuple[VatRate, ...] = ()
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    note: str | None = None
