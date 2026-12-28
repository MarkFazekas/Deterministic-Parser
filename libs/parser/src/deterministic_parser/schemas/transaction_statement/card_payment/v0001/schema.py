"""Reads statements about one card payment.

From top to bottom: the bank and the title with the currency, the holder beside the numbers of the account, a table
with one transaction, and at the end the contacts of the bank beside a legal text. Each page ends with a copyright line
and its number.
"""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from functools import partial
from itertools import takewhile
from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.text_flow import TextFlow
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.check import find_heading
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.closing import (
    add_flow,
    read_closing,
    read_last_lines,
    split_pages,
)
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import Frame
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.top import (
    TOP_LABELS,
    read_heading,
    read_top,
)
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.transaction import (
    TABLE_LABELS,
    Table,
    find_header,
    is_in_table,
    read_transaction,
)
from deterministic_parser.schemas.transaction_statement.document_type import TransactionStatement

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


class CardPaymentData(TransactionStatement):
    """The data of a statement about one card payment. The layout has no currency symbols, only ISO 4217 codes."""

    issue_date: date
    currency: str
    # Empty if the bank is only shown as a logo.
    bank_name: str | None = None
    account_holder: str | None = None
    # The layout has no labels for its lines.
    account_holder_address: str | None = None
    bic: str | None = None
    value_date: date
    description: str | None = None
    # The merchant with its place.
    paid_to: str | None = None
    # As it is printed, usually masked.
    card_number: str | None = None
    authorization_code: str | None = None
    money_out: Decimal
    money_out_currency: str


def read(document: Document) -> None:
    """Reads the statement from top to bottom."""
    heading = find_heading(document.pages[0])
    if heading is None:
        message = "The title is not on the first page"
        raise SchemaError(message)
    read_heading(document, heading)
    frame = Frame(heading.title.right, heading.subtitle.size, TextFlow({}))
    pages = split_pages(frame, document.pages)
    read_last_lines(document, frame, pages)
    lines = [line for page in pages for line in page.lines]
    place = find_header(frame, lines)
    frame = add_flow(frame, pages, lines[place])
    read_top(document, frame, heading, lines[: place + 1])
    below = lines[place + 1 :]
    rows = list(takewhile(partial(is_in_table, frame), below))
    table = Table(lines[place], rows)
    read_transaction(document, frame, table, heading.currency.text)
    end = below[len(rows) :]
    read_closing(document, frame, pages, table.header.page, end)


LABELS = (*TOP_LABELS, *TABLE_LABELS)
SCHEMA = Schema(model=CardPaymentData, read=read, labels=LABELS)
