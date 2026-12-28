"""The output model of the layout."""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """An ordered item."""

    # It usually starts with a product code and a colon, but a name can have a colon too.
    name: str
    # The lines below the name, such as the material.
    details: str | None = None
    quantity: Decimal
    # For the whole quantity. No unit price is printed.
    amount: Decimal


class ExoticIndiaData(Invoice):
    """The data of an invoice."""

    total: Decimal
    # As it is printed, because "$" does not say which dollar it is.
    currency_symbol: str
    # The name in the greeting.
    customer_name: str | None = None
    items: tuple[Item, ...] = ()
    # Negative, because the layout prints "(-)" before it.
    adjustment: Decimal | None = None
    exporter_address: str | None = None
    billing_address: str | None = None
