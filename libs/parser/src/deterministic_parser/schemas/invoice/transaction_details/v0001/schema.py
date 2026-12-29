"""Reads the page with the details of one payment, which its sender prints from the site of a payment provider.

From top to bottom: the title, the fields in rows of four columns, and sections with large headings: the address, the
activity, the items of the order, the details of the amount, and the receiver. Nearly every part can be missing, and
the next ones move up. The distances between the parts stay the same, so a stray text between two of them is noticed.

The page of a refund or of a conversion between currencies is not known, so it is never read completely.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.transaction_details import labels
from deterministic_parser.schemas.invoice.transaction_details.customer import find_receiver, read_customer
from deterministic_parser.schemas.invoice.transaction_details.fields import read_fields
from deterministic_parser.schemas.invoice.transaction_details.grid import find_fields
from deterministic_parser.schemas.invoice.transaction_details.parts import (
    find_known_sections,
    open_sheet,
    read_sections,
)
from deterministic_parser.schemas.invoice.transaction_details.sections import read_address, read_tracking
from deterministic_parser.schemas.invoice.transaction_details.top import read_gross, read_names
from deterministic_parser.schemas.invoice.transaction_details.v0001.design import DESIGN
from deterministic_parser.schemas.invoice.transaction_details.v0001.details import read_amounts
from deterministic_parser.schemas.invoice.transaction_details.v0001.model import TransactionDetailsData
from deterministic_parser.schemas.invoice.transaction_details.v0001.typed import read_memo, read_note

if TYPE_CHECKING:
    from deterministic_parser.schema import Document

ABOVE_AMOUNTS = MappingProxyType(
    {labels.BILLING_ADDRESS: read_address, labels.TRACKING: read_tracking},
)
BELOW_AMOUNTS = MappingProxyType(
    {labels.CUSTOMER: read_customer, labels.MEMO: read_memo},
)


def read(document: Document) -> None:
    """Reads the page from top to bottom. Without the gross amount, nobody knows the currency."""
    sheet, parts = open_sheet(document, DESIGN)
    sections = dict(find_known_sections(parts))
    receiver = find_receiver(sheet.frame, sections.get(labels.CUSTOMER))
    names = read_names(document, parts, receiver)
    fields = find_fields(parts)
    read_fields(sheet, fields)
    note = read_note(sheet, fields, names)
    read_sections(sheet, sections, ABOVE_AMOUNTS)
    paid = read_gross(sheet, fields)
    if paid:
        read_amounts(sheet, sections, paid, note)
    read_sections(sheet, sections, BELOW_AMOUNTS)


SCHEMA = Schema(model=TransactionDetailsData, read=read, labels=labels.LABELS)
