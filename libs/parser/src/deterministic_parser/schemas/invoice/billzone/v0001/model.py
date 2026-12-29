"""The data of the documents of billzone."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice"]


class Item(BaseModel):
    """A row of the table."""

    name: str
    quantity: Decimal
    unit: str
    unit_price: Decimal
    net: Decimal
    # In percent.
    vat_rate: Decimal
    # As it is printed in brackets behind the rate. The layout does not say what it stands for.
    vat_code: str | None = None
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The sums of all rows with the same rate and code."""

    # In percent.
    rate: Decimal
    code: str | None = None
    net: Decimal
    vat: Decimal
    gross: Decimal


class BillzoneData(Invoice):
    """The data of an invoice."""

    total: Decimal
    # As it is printed, in both languages.
    title: str
    # It is empty if the English wording of the title is not known, because the kind decides what the document is worth.
    kind: Kind | None = None
    supply_date: date | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_website: str | None = None
    # One on each line, as they are printed. They have no label, so nothing says for certain what each of them is.
    seller_numbers: str | None = None
    # With all that stands beside it if the footer does not repeat the name of a bank.
    payment_method: str | None = None
    bank_name: str | None = None
    bank_account: str | None = None
    bank_iban: str | None = None
    bank_swift_code: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    buyer_vat_id: str | None = None
    # The number that the seller gives to the buyer.
    buyer_code: str | None = None
    # The billing service that made the document.
    service_provider: str | None = None
    items: tuple[Item, ...] = ()
    comment: str | None = None
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    vat_rates: tuple[VatRate, ...] = ()
