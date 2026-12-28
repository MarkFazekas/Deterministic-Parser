"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the purchases. A discount and a tax are rows like the others."""

    quantity: Decimal
    description: str | None = None
    unit_price: Decimal
    total: Decimal


class Payment(BaseModel):
    """A payment, or a returned one, whose amount is negative."""

    payment_date: date
    # Such as "Credit Card - Approved".
    description: str
    amount: Decimal


class Due(BaseModel):
    """An amount that is still to be paid; it is negative if too much was paid."""

    due_date: date | None = None
    # Such as "Current".
    status: str
    amount: Decimal


class ShiftNetworkData(Invoice):
    """The data of an invoice. Its total is that of the purchases, before any payment."""

    # The total of the purchases. What is still to be paid is in `balance_due`.
    total: Decimal
    # The printed symbol or code of the currency.
    currency_symbol: str
    # The name and the address. The layout does not label their lines.
    seller: str | None = None
    buyer: str | None = None
    items: tuple[Item, ...] = ()
    payments: tuple[Payment, ...] = ()
    total_payments: Decimal
    payments_due: tuple[Due, ...]
    # The total without the payments, and the part of it that has to be paid now.
    outstanding_balance: Decimal
    balance_due: Decimal
    access_url: str | None = None
    offers_url: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
