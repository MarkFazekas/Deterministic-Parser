"""The output model of the layout."""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from deterministic_parser.schemas.invoice.document_type import Invoice


class PurchaseConfirmedData(Invoice):
    """The data of a receipt for one product. It has no due date, because it is paid already."""

    currency: str
    # Always "receipt".
    kind: str
    # What is printed as "Total paid", and once more at the top.
    total: Decimal
    amount_paid: Decimal
    # The name and the email address. The layout has no labels for them, nor for the lines of the addresses.
    seller: str | None = None
    seller_address: str | None = None
    seller_tax_number: str | None = None
    buyer: str | None = None
    transaction_number: str | None = None
    payment_method: str | None = None
    # For a card, there is a picture of its brand instead of the payment method.
    card_last_digits: str | None = None
    product: str | None = None
    price: Decimal
    subtotal: Decimal
    coupon_code: str | None = None
    # What the coupon promises: a part of the price in percent, or an amount.
    coupon_rate: Decimal | None = None
    coupon_amount: Decimal | None = None
    # Such as "once" or "forever".
    coupon_duration: str | None = None
    # What the coupon takes off, with its printed sign, so it is negative.
    discount: Decimal | None = None
    # In percent.
    tax_rate: Decimal | None = None
    tax: Decimal | None = None
