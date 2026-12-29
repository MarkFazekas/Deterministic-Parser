"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table."""

    name: str
    price: Decimal
    quantity: Decimal
    subtotal: Decimal


class TermsAndNotesData(Invoice):
    """The data of a receipt. It has no invoice number and no issue date, but a number of its own and a payment date.

    `total` is what is printed as "Total". Some receipts have only the paid amount, and older ones only the total, so
    neither is ever taken for the other.
    """

    currency: str
    # Always "receipt".
    kind: str
    receipt_number: str | None = None
    payment_date: date | None = None
    seller_name: str | None = None
    # The phone number, the address and the website. The layout has no labels for them.
    seller_details: str | None = None
    # The name, the phone number, the email address and the address, without labels too.
    buyer: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    # With its printed sign, so it is negative.
    discount: Decimal | None = None
    amount_paid: Decimal | None = None
    terms: str | None = None
