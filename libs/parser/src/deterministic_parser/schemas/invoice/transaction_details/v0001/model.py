"""The output model of the layout."""

from datetime import date, time  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Activity(BaseModel):
    """What happened to the payment on one day, such as its authorization."""

    day: date
    # Such as "Authorization to Sample Ltd".
    kind: str
    details: str | None = None
    # All amounts have their printed signs.
    gross_amount: Decimal
    fee_amount: Decimal
    net_amount: Decimal


class Item(BaseModel):
    """A line of the order."""

    item_id: str | None = None
    name: str
    quantity: Decimal
    price: Decimal
    subtotal: Decimal


class TransactionDetailsData(Invoice):
    """The data of one payment that was sent.

    Of the shared fields, only the currency and the invoice number of the seller are filled. The date is that of the
    payment and not that of an invoice. The amounts are printed as they change the account of the buyer, so what was
    paid is negative, and the total of an invoice would not be.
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
    billing_agreement_id: str | None = None
    reason: str | None = None
    # What the buyer wrote to the seller.
    note: str | None = None
    billing_address: str | None = None
    # Whether the payment provider has confirmed the address.
    billing_address_status: str | None = None
    activities: tuple[Activity, ...] = ()
    items: tuple[Item, ...] = ()
    # The "Purchase Total" below the items, which is positive.
    order_total: Decimal | None = None
    # The only row above the fee if there is no order. It has the text of the note as its name.
    service: str | None = None
    service_amount: Decimal | None = None
    # The "Purchase Total" in the details of the amount. The page prints it with or without a minus sign.
    purchase_total: Decimal | None = None
    sales_tax: Decimal | None = None
    shipping_amount: Decimal | None = None
    handling_amount: Decimal | None = None
    insurance_amount: Decimal | None = None
    # It makes the payment smaller, so it is positive.
    discount: Decimal | None = None
    # The gross amount once more, as the sum of the rows above it.
    gross_amount_in_details: Decimal | None = None
    # The whole label of the fee, which starts with the name of the payment provider.
    fee_name: str | None = None
    # It was zero in every original, so nothing proves who pays it.
    transaction_fee: Decimal
    net_amount: Decimal
    # What the bank of a card has answered.
    card_details: str | None = None
    # The seller, and its web address, email address and phone number without labels.
    receiver: str | None = None
    receiver_contact: str | None = None
    receiver_status: str | None = None
    memo: str | None = None
