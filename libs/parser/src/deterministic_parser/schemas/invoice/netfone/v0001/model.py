"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import Literal

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice

Kind = Literal["invoice"]


class Item(BaseModel):
    """A row of the table with the contract and the phone number to which it belongs."""

    # It is empty if the subtotal of the contract does not repeat its number.
    contract_number: str | None = None
    # Some rows belong to the contract itself. It is also empty if the subtotal does not repeat the number.
    phone_number: str | None = None
    # The heading above the row, such as that of the monthly fees. Rows of the contract itself have none.
    group: str | None = None
    description: str
    # In percent.
    vat_rate: Decimal
    # An item has either a quantity or a duration.
    quantity: Decimal | None = None
    # The minutes and seconds of calls as they are printed, such as "17:45". The net amount follows the exact time of
    # each call, so it is not always the product of this duration and the price.
    duration: str | None = None
    unit: str | None = None
    unit_price: Decimal
    net: Decimal
    vat: Decimal
    gross: Decimal


class PhoneNumber(BaseModel):
    """The subtotals of a phone number."""

    contract_number: str | None = None
    number: str
    net: Decimal
    vat: Decimal
    gross: Decimal


class Contract(BaseModel):
    """The subtotals of a contract, with those of its phone numbers."""

    number: str
    name: str | None = None
    net: Decimal
    vat: Decimal
    gross: Decimal


class VatRate(BaseModel):
    """The sums of all rows with the same rate, rounded. That of 0 % also has the rounding in it."""

    # In percent.
    rate: Decimal
    net: Decimal
    vat: Decimal


class NetfoneData(Invoice):
    """The data of a phone bill. Amounts keep their printed sign."""

    # It is less than zero if the customer gets money back; see `amount_payable`.
    total: Decimal | None = None
    # As it is printed at the net and the gross amounts, such as "Ft".
    currency_symbol: str | None = None
    # As it is printed.
    title: str | None = None
    # It is empty if the title is not a known one, because the kind decides what the document is worth.
    kind: Kind | None = None
    customer_number: str | None = None
    supply_date: date | None = None
    payment_method: str | None = None
    seller_name: str | None = None
    seller_address: str | None = None
    seller_bank: str | None = None
    seller_bank_account: str | None = None
    seller_tax_number: str | None = None
    seller_phone: str | None = None
    seller_email: str | None = None
    seller_website: str | None = None
    buyer_name: str | None = None
    buyer_address: str | None = None
    buyer_tax_number: str | None = None
    # To which the document is sent, with the name above it.
    mailing_address: str | None = None
    items: tuple[Item, ...] = ()
    phone_numbers: tuple[PhoneNumber, ...] = ()
    contracts: tuple[Contract, ...] = ()
    # What the rounding of the total has added. It is no item.
    rounding: Decimal | None = None
    # These two are rounded on their own, so together they can be one unit more or less than the total.
    net_total: Decimal | None = None
    vat_total: Decimal | None = None
    vat_rates: tuple[VatRate, ...] = ()
    # The whole line as it is printed. The words are not compared with the total.
    total_in_words: str | None = None
    # Nothing if the total is less than zero.
    amount_payable: Decimal | None = None
    # The sentence with the asterisk below the amount to pay.
    footnote: str | None = None
    # A message of the company to its customers.
    notice: str | None = None
