"""Reads the older design of the page with the details of one payment, whose tables stand in boxes.

It has the parts of version 0001 in the same order, but not all of them: nothing about the steps of the payment, no note
and no memo. The gross amount is as large as the other fields, and it moves up with them if one is missing.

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
from deterministic_parser.schemas.invoice.transaction_details.v0002.design import DESIGN
from deterministic_parser.schemas.invoice.transaction_details.v0002.details import read_amounts
from deterministic_parser.schemas.invoice.transaction_details.v0002.model import TransactionDetailsData

if TYPE_CHECKING:
    from deterministic_parser.schema import Document

READERS = MappingProxyType(
    {
        labels.BILLING_ADDRESS: read_address,
        labels.TRACKING: read_tracking,
        labels.CUSTOMER: read_customer,
    }
)


def read(document: Document) -> None:
    """Reads the page from top to bottom. Without the gross amount, nobody knows the currency."""
    sheet, parts = open_sheet(document, DESIGN)
    sections = dict(find_known_sections(parts))
    receiver = find_receiver(sheet.frame, sections.get(labels.CUSTOMER))
    read_names(document, parts, receiver)
    fields = find_fields(parts)
    read_fields(sheet, fields)
    read_sections(sheet, sections, READERS)
    paid = read_gross(sheet, fields)
    if paid:
        read_amounts(sheet, sections, paid)


SCHEMA = Schema(model=TransactionDetailsData, read=read, labels=labels.LABELS)
