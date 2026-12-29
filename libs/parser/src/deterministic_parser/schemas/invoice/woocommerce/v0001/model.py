"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table."""

    description: str
    # Only as it is printed: nothing else on the page depends on it, so nothing checks it.
    quantity: Decimal
    # For the whole row, and not for one piece, because the rows add up to the subtotal. The label on the page is "Price".
    amount: Decimal


class WooCommerceData(Invoice):
    """The data of an invoice. The layout has no due date."""

    total: Decimal
    # As it is printed behind each amount. The currency is empty if the symbol does not say which one it is.
    currency_symbol: str
    # The name and the address, which have no labels of their own.
    seller: str | None = None
    # The same of the buyer, with the email address, and without the line of the tax number.
    buyer: str | None = None
    buyer_tax_number: str | None = None
    order_number: str | None = None
    order_date: date | None = None
    payment_method: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    # The text at the end, such as bank details.
    footer: str | None = None
