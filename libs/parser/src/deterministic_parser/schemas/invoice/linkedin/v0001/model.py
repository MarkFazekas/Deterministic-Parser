"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table with a rate and a quantity. The rows are numbered on the page, in the order of the list."""

    name: str
    # What stands below the name, such as the period that is paid.
    details: str | None = None
    rate: Decimal
    quantity: Decimal
    price: Decimal


class LinkedinInvoice(Invoice):
    """The data of an invoice.

    The layout prints an effective date and a transaction date. Neither is called the date of issue, so `issue_date`
    stays empty.
    """

    currency: str
    total: Decimal
    effective_date: date | None = None
    transaction_id: str | None = None
    transaction_date: date | None = None
    buyer_email: str | None = None
    # The amount at the top. It is the total in every known document.
    amount: Decimal
    billing_frequency: str | None = None
    payment_method: str | None = None
    # The name, and the postcode with the country.
    buyer: str | None = None
    buyer_vat_number: str | None = None
    # The text in the box beside the buyer. It has no label.
    buyer_details: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_vat_number: str | None = None
    items: tuple[Item, ...] = ()
    # The last row of the table, without a rate and a quantity. The amount has its printed sign, so it is negative.
    discount_name: str | None = None
    discount: Decimal | None = None
    # After the discount.
    subtotal: Decimal
    tax_rate: Decimal
    tax: Decimal
    amount_paid: Decimal
    balance: Decimal
