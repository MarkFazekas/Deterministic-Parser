"""The output model of the layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time

from pydantic import BaseModel

from deterministic_parser.schemas.invoice.document_type import Invoice


class Item(BaseModel):
    """A row of the table."""

    number: int
    # The name of the product, and mostly its category. The layout does not tell where the second one starts.
    description: str | None = None
    quantity: Decimal
    unit_price: Decimal
    total: Decimal


class HotmartData(Invoice):
    """The data of an invoice."""

    total: Decimal
    # As it is printed at the amounts, such as "€".
    currency_symbol: str
    transaction_number: str | None = None
    # The name under which the payment is on the statement of the buyer's bank.
    statement_descriptor: str | None = None
    purchase_date: date | None = None
    # The name and the address, which have no labels.
    seller: str | None = None
    seller_vat_number: str | None = None
    buyer: str | None = None
    buyer_email: str | None = None
    buyer_vat_number: str | None = None
    items: tuple[Item, ...] = ()
    subtotal: Decimal
    # In percent.
    tax_rate: Decimal
    tax: Decimal
    # What the asterisk at the tax refers to, such as a reverse charge.
    tax_note: str | None = None
    # What paying in instalments costs. Older invoices call it interest.
    installment_fee: Decimal
    # The address of a web page.
    help_center: str | None = None
