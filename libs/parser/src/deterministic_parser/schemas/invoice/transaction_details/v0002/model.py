"""The output model of the layout."""

from datetime import date, time  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A line of the order."""

    item_id: str | None = None
    name: str
    quantity: Decimal
    price: Decimal
    subtotal: Decimal


class TransactionDetailsData(Invoice):
    """The data of one payment that was sent.

    Each field means the same as the one of this name in version 0001. Of the shared fields, only the currency and the
    invoice number of the seller are filled. The amounts are printed as they change the account of the buyer, so what
    was paid is negative.
    """

    currency: str
    # Such as "Payment sent to Sample Ltd".
    title: str | None = None
    transaction_date: date | None = None
    transaction_time: time | None = None
    # As it is printed, such as "PST".
    time_zone: str | None = None
    transaction_type: str | None = None
    transaction_id: str | None = None
    # What left the account, so it is negative.
    gross_amount: Decimal
    transaction_status: str | None = None
    billing_address: str | None = None
    # Whether the payment provider has confirmed the address.
    billing_address_status: str | None = None
    items: tuple[Item, ...] = ()
    # The "Purchase Total" below the items, which is positive.
    order_total: Decimal | None = None
    # The "Purchase Total" in the details of the amount, which is negative. The page always prints all rows but the
    # discount, also if they are zero.
    purchase_total: Decimal
    sales_tax: Decimal
    shipping_amount: Decimal
    handling_amount: Decimal
    insurance_amount: Decimal
    # It makes the payment smaller, so it is positive.
    discount: Decimal | None = None
    # The gross amount once more, as the sum of the rows above it.
    gross_amount_in_details: Decimal
    # The whole label of the fee, which starts with the name of the payment provider.
    fee_name: str
    # It was zero in every original, so nothing proves who pays it.
    transaction_fee: Decimal
    net_amount: Decimal
    # The seller, and its web address, email address and phone number without labels.
    receiver: str | None = None
    receiver_contact: str | None = None
    receiver_status: str | None = None
