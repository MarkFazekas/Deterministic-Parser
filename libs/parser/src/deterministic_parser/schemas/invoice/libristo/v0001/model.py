"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice", "order"]


class Item(BaseModel):
    """A row of the table above its last rows."""

    name: str
    # The last word of the description, such as an ISBN, where the way in which it is printed proves that it is a code.
    code: str | None = None
    quantity: Decimal
    # In percent.
    vat_rate: Decimal
    # Of the whole row. The page has it twice below the same label, and no original shows a second meaning.
    amount: Decimal


class VatRate(BaseModel):
    """The row of the VAT summary, which has a currency of its own."""

    # In percent.
    rate: Decimal
    net: Decimal
    vat: Decimal
    gross: Decimal
    currency: str | None = None
    # As it is printed.
    currency_symbol: str


class LibristoData(Invoice):
    """The data of an invoice or an order. All amounts but those of the VAT summary are in the currency of the total."""

    # The sum of all rows, without VAT.
    total: Decimal
    # As it is printed at the total, such as "Ft".
    currency_symbol: str
    # As it is printed.
    title: str
    # It is empty if the title is not a known one, because the kind decides what the document is worth.
    kind: Kind | None = None
    # The number below the title. It is repeated as `invoice_number` or `order_number` if the kind is known.
    number: str | None = None
    order_number: str | None = None
    supply_date: date | None = None
    # The name and the address. Nothing on the page tells where the name ends.
    seller: str | None = None
    seller_company_number: str | None = None
    seller_tax_number: str | None = None
    # A sentence about the register in which the seller stands.
    seller_registration: str | None = None
    seller_email: str | None = None
    seller_phone: str | None = None
    seller_website: str | None = None
    # The name and the address, as those of the seller.
    buyer: str | None = None
    buyer_company_number: str | None = None
    buyer_tax_number: str | None = None
    # The name and the address of the recipient.
    delivery: str | None = None
    # The line above the table, for those who pack the goods.
    goods_count: Decimal | None = None
    packing_code: str | None = None
    recipient: str | None = None
    carrier_code: str | None = None
    items: tuple[Item, ...] = ()
    # The last rows of the table.
    shipping: Decimal | None = None
    carrier: str | None = None
    # It is negative, as it is printed.
    discount: Decimal | None = None
    rounding: Decimal | None = None
    vat_rates: tuple[VatRate, ...] = ()
    # Why there is no VAT.
    tax_note: str | None = None
    # It is negative, as it is printed.
    paid: Decimal | None = None
    amount_due: Decimal | None = None
    # What one unit of `currency` is worth in the currency of the VAT summary.
    exchange_rate: Decimal | None = None
    exchange_rate_date: date | None = None
