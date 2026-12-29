"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "credit note"]


class Item(BaseModel):
    """A row of the table."""

    name: str
    # One flowing text: the meaning of the VAT code, a list with a number, a note and the exemption, as far as present.
    note: str | None = None
    quantity: Decimal
    unit: str
    # Without the VAT.
    unit_price: Decimal
    net: Decimal
    # In percent. An item has either a rate or a code that says why there is no VAT.
    vat_rate: Decimal | None = None
    vat_code: str | None = None
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The VAT of all items with the same rate or code."""

    # In percent.
    rate: Decimal | None = None
    code: str | None = None
    # What the code stands for.
    name: str | None = None
    vat: Decimal


class NavOnlineData(Invoice):
    """The data of an invoice or a credit note. Amounts keep their printed sign, so those of a credit are negative."""

    # The amount payable.
    total: Decimal
    # As it is printed.
    title: str
    # The layout calls a credit note a cancellation invoice. It is empty if the title is not a known one.
    kind: Kind | None = None
    # The number of the invoice that a credit note cancels.
    other_document_number: str | None = None
    # The name with the address, because nothing but the bold letters tells where a long name ends.
    seller: str | None = None
    seller_tax_number: str | None = None
    seller_registration_number: str | None = None
    seller_vat_number: str | None = None
    bank_account: str | None = None
    # The line below the numbers, which has no label. It mostly says what the seller is, such as a cooperative.
    seller_note: str | None = None
    buyer: str | None = None
    buyer_tax_number: str | None = None
    payment_method: str | None = None
    supply_date: date | None = None
    # The first and the last day of a supply that lasts longer.
    supply_start: date | None = None
    supply_end: date | None = None
    # What is printed beside the period, without a label.
    period_note: str | None = None
    items: tuple[Item, ...] = ()
    net_total: Decimal
    vat_rates: tuple[VatRate, ...] = ()
    vat_total: Decimal
    gross_total: Decimal
