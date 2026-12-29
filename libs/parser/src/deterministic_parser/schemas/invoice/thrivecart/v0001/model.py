"""The output model of the layout."""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class LaterPayment(BaseModel):
    """A payment that is due later, such as a monthly one. It is not part of the total."""

    description: str
    amount: Decimal


class Item(BaseModel):
    """What is paid now."""

    description: str
    # The small print below the description. It can name another amount than the one that is paid.
    note: str | None = None
    amount: Decimal
    # The indented rows below the item.
    later_payments: tuple[LaterPayment, ...] = ()


class ThriveCartData(Invoice):
    """The data of an invoice. It has no due date, because it is made when the buyer has paid."""

    currency: str
    # The last row of the totals, and the same amount in large letters at the top.
    total: Decimal
    headline_total: Decimal
    # The name and the address, which have no labels of their own. It is empty if the page does not show the seller.
    seller: str | None = None
    # The name, the address and all that the buyer has added, such as a tax number.
    buyer: str | None = None
    # Such as "credit card".
    payment_method: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal | None = None
    # In percent.
    tax_rate: Decimal | None = None
    tax: Decimal | None = None
    # An email address or a web address.
    support_contact: str | None = None
