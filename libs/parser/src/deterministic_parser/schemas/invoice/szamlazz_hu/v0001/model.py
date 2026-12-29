"""The data of the documents of szamlazz-hu."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "proforma", "credit note", "advance invoice", "final invoice"]


class Item(BaseModel):
    """A row of the table. A discount is a row with a negative price."""

    name: str
    # The small print below the name.
    note: str | None = None
    quantity: Decimal
    unit: str | None = None
    unit_price: Decimal
    net: Decimal
    # In percent. A row has either a rate or a code, such as that of an exemption.
    vat_rate: Decimal | None = None
    vat_code: str | None = None
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The VAT of all rows with the same rate or code."""

    # In percent.
    rate: Decimal | None = None
    # What is printed for a code: the code itself or what it stands for.
    name: str | None = None
    vat: Decimal


class SzamlazzHuData(Invoice):
    """The data of an invoice, a proforma or a credit note. Amounts keep their printed sign."""

    total: Decimal
    # As it is printed at the total, such as "Ft".
    currency_symbol: str
    # As it is printed, with the number of another document if it has one.
    title: str
    # It is empty if the wording of the title is not known, because the kind decides what the document is worth.
    kind: Kind | None = None
    # The one in the title: of the proforma before an invoice, of the invoice that a credit note cancels, or of the
    # advance invoice before a final one.
    other_document_number: str | None = None
    # The sentences beside the number of the document and below the total. In a language that the schema does not know,
    # they can say anything about the worth of the document, such as that it is cancelled.
    electronic_note: str | None = None
    signature_note: str | None = None
    supply_date: date | None = None
    payment_method: str | None = None
    order_number: str | None = None
    # The name and the address.
    seller: str | None = None
    seller_tax_number: str | None = None
    seller_phone: str | None = None
    seller_mailing_address: str | None = None
    # With the SWIFT code if it is printed behind the name.
    bank_name: str | None = None
    bank_account: str | None = None
    # The name and the address.
    buyer: str | None = None
    buyer_tax_number: str | None = None
    items: tuple[Item, ...] = ()
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    vat_rates: tuple[VatRate, ...] = ()
    comment: str | None = None
