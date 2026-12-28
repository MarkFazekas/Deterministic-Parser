"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class CustomField(BaseModel):
    """A line above the parties whose name the seller has chosen."""

    name: str
    text: str


class Item(BaseModel):
    """A row of the table."""

    description: str | None = None
    # The last line of the description, if it is a period, as it is printed and as dates.
    period: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    quantity: Decimal
    # A credit has none.
    unit_price: Decimal | None = None
    # In percent.
    tax_rate: Decimal | None = None
    # The number of one of the `tax_notes`.
    tax_note_number: int | None = None
    amount: Decimal


class Discount(BaseModel):
    """A row of the totals such as `WELCOME (10% off)`. The amount has its printed sign, so it is negative."""

    name: str
    percent_off: Decimal | None = None
    amount_off: Decimal | None = None
    amount: Decimal


class TaxRow(BaseModel):
    """A row of the totals such as `VAT (20% on €64.90)`."""

    name: str
    # In percent.
    rate: Decimal
    base: Decimal
    amount: Decimal


class TaxNote(BaseModel):
    """A sentence about the tax, such as that of a reverse charge. It has no number if it is a row of the totals."""

    number: int | None = None
    text: str


class Payment(BaseModel):
    """A row of the payment history of a receipt."""

    method: str
    payment_date: date
    amount: Decimal
    receipt_number: str


class StripeData(Invoice):
    """The data of an invoice or a receipt. A receipt has a payment date and a paid amount instead of what is due."""

    total: Decimal
    # As it is printed at the amounts. "$" alone does not say which dollar it is; then the currency is empty.
    currency_symbol: str
    # Either "invoice" or "receipt".
    kind: str
    receipt_number: str | None = None
    payment_date: date | None = None
    payment_method: str | None = None
    custom_fields: tuple[CustomField, ...] = ()
    # The large name at the top right, if there is no logo.
    brand: str | None = None
    # The start of `seller`, if it is certain where the name ends.
    seller_name: str | None = None
    # The name and the address.
    seller: str | None = None
    seller_handle: str | None = None
    seller_tax_ids: str | None = None
    buyer: str | None = None
    ship_to: str | None = None
    # The text above the table.
    memo: str | None = None
    # Whether the header of the table says that its prices are without tax; empty if it says nothing.
    prices_exclude_tax: bool | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    discounts: tuple[Discount, ...] = ()
    total_excluding_tax: Decimal | None = None
    taxes: tuple[TaxRow, ...] = ()
    tax_notes: tuple[TaxNote, ...] = ()
    amount_due: Decimal | None = None
    amount_paid: Decimal | None = None
    # The text below the totals.
    notes: str | None = None
    bank_account_holder: str | None = None
    bank_name: str | None = None
    bank_routing_number: str | None = None
    bank_account_number: str | None = None
    bank_swift_code: str | None = None
    bank_reference: str | None = None
    payments: tuple[Payment, ...] = ()
    # The small print above the footer of a receipt.
    subscription_notice: str | None = None
