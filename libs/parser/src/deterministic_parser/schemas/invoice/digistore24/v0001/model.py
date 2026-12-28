"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table."""

    product_number: str | None = None
    description: str | None = None
    unit_price: Decimal
    quantity: Decimal
    total_price: Decimal


class Digistore24Data(Invoice):
    """The data of an invoice or a credit note, whose amounts are negative."""

    currency: str
    total: Decimal
    # Either "invoice" or "credit note", or empty if the title is not known. It says what `invoice_number` is.
    kind: str | None = None
    order_number: str | None = None
    customer_number: str | None = None
    # The invoice to which a credit note belongs.
    original_invoice_number: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    # The lines at the bottom of each page, such as its numbers for the tax.
    seller_details: str | None = None
    buyer: str | None = None
    items: tuple[Item, ...] = ()
    discount_code: str | None = None
    # In percent. Both have their printed sign, so they are usually negative on an invoice.
    discount_rate: Decimal | None = None
    discount: Decimal | None = None
    net_sum: Decimal
    tax_country: str | None = None
    # In percent.
    tax_rate: Decimal
    tax: Decimal
    service_date: date | None = None
    payment_conditions: str | None = None
    # The other text below the totals. Its paragraphs have no labels.
    notes: str | None = None
