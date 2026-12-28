"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Self

from pydantic import BaseModel, model_validator

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table."""

    number: int
    # The name of the product, and mostly its category. The layout does not tell where the second one starts.
    description: str | None = None
    quantity: Decimal
    unit_price: Decimal
    total: Decimal


class HotmartData(Invoice):
    """The data of an invoice."""

    total: Decimal
    # As it is printed at the amounts, such as "€".
    currency_symbol: str
    transaction_number: str | None = None
    # The name under which the payment is on the statement of the buyer's bank.
    statement_descriptor: str | None = None
    purchase_date: date | None = None
    # The name and the address, which have no labels.
    seller: str | None = None
    seller_vat_number: str | None = None
    buyer: str | None = None
    buyer_email: str | None = None
    buyer_vat_number: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    # In percent.
    tax_rate: Decimal
    tax: Decimal
    # What the asterisk at the tax refers to, such as a reverse charge.
    tax_note: str | None = None
    # An invoice has exactly one of these two. Every known one with interest prints zero, so nothing tells whether it
    # means the same as the fee of the others.
    installment_fee: Decimal | None = None
    interest: Decimal | None = None
    # The address of a web page.
    help_center: str | None = None

    @model_validator(mode="after")
    def check_fee(self) -> Self:
        """Refuses data without one of the two fees."""
        if (self.installment_fee is None) == (self.interest is None):
            message = "Either the installment fee or the interest is required"
            raise ValueError(message)
        return self
