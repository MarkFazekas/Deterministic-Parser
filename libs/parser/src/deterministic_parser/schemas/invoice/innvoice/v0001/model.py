"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "proforma"]


class Item(BaseModel):
    """A row of the table, with the lines below its description."""

    name: str
    # The text in italics below the description.
    note: str | None = None
    quantity: Decimal
    unit: str
    # Without the VAT.
    unit_price: Decimal
    net: Decimal
    # In percent.
    vat_rate: Decimal
    # Such as "EX" in "0% - EX", which says why there is no VAT.
    vat_code: str | None = None
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The amounts of all items with the same rate and code."""

    # In percent.
    rate: Decimal
    code: str | None = None
    # What the code stands for, which one of the notes says.
    name: str | None = None
    net: Decimal
    vat: Decimal
    gross: Decimal


class InnvoiceData(Invoice):
    """The data of an invoice or a proforma."""

    # The amount payable.
    total: Decimal
    # As it is printed at the total, such as "Ft".
    currency_symbol: str
    # As it is printed. Nobody compares the words with the total.
    total_in_words: str | None = None
    # As it is printed, on two lines.
    title: str
    # It is empty if the title is not a known one, because the kind decides what the document is worth.
    kind: Kind | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_tax_number: str | None = None
    seller_eu_tax_number: str | None = None
    bank_account: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    payment_method: str | None = None
    # A proforma has none.
    supply_date: date | None = None
    items: tuple[Item, ...] = ()
    vat_rates: tuple[VatRate, ...] = ()
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    # All lines below the total as they are printed. The next two fields repeat what known sentences in them say.
    notes: str | None = None
    # That of the proforma from which an invoice is made, or that of the proforma itself.
    proforma_number: str | None = None
    # It is empty if no known sentence says it, which does not mean that nobody has paid.
    is_paid: bool | None = None
