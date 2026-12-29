"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "proforma"]


class Item(BaseModel):
    """A description, a note and a row of numbers."""

    # Without the classification, if that has the form or the label that the layout prints.
    name: str
    # The code of the goods or the service, which stands in brackets at the end of the description.
    classification: str | None = None
    note: str | None = None
    quantity: Decimal
    unit: str | None = None
    # In percent.
    discount_rate: Decimal
    # Before the discount and without the VAT.
    unit_price: Decimal
    net: Decimal
    # In percent. An item has either a rate or a code that says why there is no VAT.
    vat_rate: Decimal | None = None
    vat_code: str | None = None
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The amounts of all items with the same rate or code."""

    # In percent.
    rate: Decimal | None = None
    code: str | None = None
    # What the code stands for.
    name: str | None = None
    net: Decimal
    vat: Decimal
    gross: Decimal


class BillsoftData(Invoice):
    """The data of an invoice or a proforma, once for all copies in the file. Amounts keep their printed sign."""

    # The amount payable.
    total: Decimal
    # As it is printed at the total, such as "Ft".
    currency_symbol: str
    # The whole line as it is printed. The words are not compared with the total.
    total_in_words: str | None = None
    # As it is printed.
    title: str
    # It is empty if the title is not a known one, because the kind decides what the document is worth.
    kind: Kind | None = None
    # The only number in the closing note, which is that of the proforma if the note is a known one.
    other_document_number: str | None = None
    # The sentences below the total. In an unknown language they can say anything about the worth of the document.
    closing_note: str | None = None
    # The number of copies that were issued, as it is printed. The file can have fewer.
    copy_count: int
    # The line below the title of each copy but the first one, which says that the copy is certified.
    copy_note: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_tax_number: str | None = None
    bank_account: str | None = None
    bank_name: str | None = None
    seller_email: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    payment_method: str | None = None
    supply_date: date | None = None
    items: tuple[Item, ...] = ()
    vat_rates: tuple[VatRate, ...] = ()
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
