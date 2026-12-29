"""The data of the documents of billingo in the older design with grey lines."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "advance invoice"]


class Item(BaseModel):
    """A row of the table. A discount or an advance that was paid before is a row with a negative price."""

    name: str
    # The small print below the name.
    note: str | None = None
    quantity: Decimal
    unit: str | None = None
    unit_price: Decimal
    # The seller chooses whether these are whole numbers or have up to two decimals.
    net: Decimal
    # In percent. A row has either a rate or a code, such as that of an exemption.
    vat_rate: Decimal | None = None
    vat_code: str | None = None
    gross: Decimal


class VatRate(BaseModel):
    """The VAT of all rows with the same rate or code."""

    # In percent.
    rate: Decimal | None = None
    # What is printed for a code.
    name: str | None = None
    vat: Decimal


class BillingoData(Invoice):
    """The data of an invoice or an advance invoice. Amounts keep their printed sign."""

    total: Decimal
    # As it is printed at the total, such as "Ft".
    currency_symbol: str
    # As it is printed.
    title: str
    # It is empty if the wording of the title is not known, because the kind decides what the document is worth.
    kind: Kind | None = None
    # Of the advance invoice that this one settles. In a language that the schema does not know, it stays in the comment.
    other_document_number: str | None = None
    supply_date: date | None = None
    payment_method: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_tax_number: str | None = None
    # That of a company, or that of a person with a business.
    seller_registration_number: str | None = None
    seller_eu_tax_number: str | None = None
    bank_account: str | None = None
    iban: str | None = None
    bank_name: str | None = None
    swift: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    items: tuple[Item, ...] = ()
    net_total: Decimal
    vat_rates: tuple[VatRate, ...] = ()
    comment: str | None = None
    # The word of the slanted stamp as it is printed, such as "PAID".
    stamp: str | None = None
