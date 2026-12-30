"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice"]


class Item(BaseModel):
    """A row of the table of a phone number."""

    name: str
    # The code of the service for the statistics, such as "CPA 00.14.20".
    classification: str | None = None
    # As it is printed, because the layout prints no year.
    period: str
    calls: int | None = None
    # The number of days, if it is a part of a month.
    quantity: Decimal
    # The days of that month, for which the unit price is.
    month_days: int | None = None
    unit: str
    # Without the VAT.
    unit_price: Decimal
    # In percent.
    vat_rate: Decimal
    # The program cuts off the last decimals, so it can be 0.01 more than the price times the quantity.
    net: Decimal
    vat: Decimal
    gross: Decimal


class Group(BaseModel):
    """The items below one heading, such as the fees of each month. One without items has no fees."""

    name: str | None = None
    items: tuple[Item, ...] = ()


class Change(BaseModel):
    """What changes the amount to pay, such as an advance that is used up."""

    description: str
    net: Decimal
    vat: Decimal
    gross: Decimal


class PhoneNumber(BaseModel):
    """The fees of one phone number."""

    number: str
    groups: tuple[Group, ...] = ()
    # The sum of the items.
    items_net: Decimal
    items_vat: Decimal
    items_gross: Decimal
    # The same with the VAT calculated from the sums, which can differ a little.
    telecom_net: Decimal
    telecom_vat: Decimal
    telecom_gross: Decimal
    changes: tuple[Change, ...] = ()
    # With the changes.
    fees_net: Decimal
    fees_vat: Decimal
    fees_gross: Decimal
    # What is left of an advance.
    advance_left: tuple[Change, ...] = ()
    # The next three are in the summary of all numbers.
    non_telecom: Decimal
    payment_changes: Decimal
    payable: Decimal


class Payment(BaseModel):
    """A payment since the previous invoice. The amount is negative."""

    description: str
    payment_date: date
    amount: Decimal


class VatRate(BaseModel):
    """The amounts of all items with the same rate and classification."""

    # In percent.
    rate: Decimal
    classification: str
    net: Decimal
    vat: Decimal


class YettelData(Invoice):
    """The data of a phone bill."""

    # The amount to pay, which is rounded.
    total: Decimal
    # As it is printed, such as "Ft".
    currency_symbol: str
    # As it is printed, in both languages.
    title: str
    # It is empty if the title is not a known one, because the kind decides what the document is worth.
    kind: Kind | None = None
    # Which copy this is.
    copy_note: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_tax_number: str | None = None
    seller_bank_account: str | None = None
    seller_website: str | None = None
    seller_phone: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    payer_name: str | None = None
    payer_address: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    supply_date: date | None = None
    payment_method: str | None = None
    customer_number: str | None = None
    billing_id: str | None = None
    # Before the changes and the rounding.
    net_total: Decimal
    vat_total: Decimal
    gross_total: Decimal
    changes: tuple[Change, ...] = ()
    # The two parts of the amount to pay.
    payable_net: Decimal
    payable_vat: Decimal
    # All lines below the amounts of the first page.
    notes: str | None = None
    # It is in the notes too.
    direct_debit_id: str | None = None
    phone_numbers: tuple[PhoneNumber, ...] = ()
    previous_invoice_number: str | None = None
    previous_balance_date: date | None = None
    previous_balance: Decimal | None = None
    payments: tuple[Payment, ...] = ()
    remaining_balance: Decimal
    # That of this invoice.
    current_balance: Decimal
    closing_balance: Decimal
    # The balance has the payments until this day.
    payments_until: date | None = None
    vat_rates: tuple[VatRate, ...] = ()
