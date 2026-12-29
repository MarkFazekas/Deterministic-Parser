"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table. The last one can be the shipping, which looks like every other row."""

    description: str
    quantity: Decimal
    # Without the VAT.
    unit_price: Decimal
    # The VAT of the whole quantity.
    tax: Decimal
    # With the VAT.
    total: Decimal


class RoundedTableData(Invoice):
    """The data of an invoice or a credit invoice. Amounts keep their printed sign, so those of a credit are negative."""

    # With the VAT.
    total: Decimal
    # As it is printed at the amounts. "$" alone does not say which dollar it is; then the currency is empty.
    currency_symbol: str
    # Either "invoice" or "credit note", which the layout calls a credit invoice. It says what `invoice_number` is.
    kind: str
    order_number: str | None = None
    order_date: date | None = None
    payment_method: str | None = None
    shipping_method: str | None = None
    # The invoice to which a credit invoice belongs.
    original_invoice_number: str | None = None
    # The names, the address, the mail address and the phone number.
    buyer: str | None = None
    buyer_tax_number: str | None = None
    ship_to: str | None = None
    ship_to_tax_number: str | None = None
    items: tuple[Item, ...] = ()
    total_excluding_tax: Decimal
    # In percent.
    tax_rate: Decimal
    tax: Decimal
    # The three columns at the end of the invoice: the name with the address, the web and mail address, and the numbers
    # of the seller, each with the label that the seller has chosen.
    seller: str | None = None
    seller_contact: str | None = None
    seller_details: str | None = None
