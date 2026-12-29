"""Reads the page with the details of one payment, which its sender prints from the site of a payment provider.

From top to bottom: the title, the fields in rows of four columns, and sections with large headings: the address, the
activity, the items of the order, the details of the amount, and the receiver. Nearly every part can be missing, and
the next ones move up. The distances between the parts stay the same, so a stray text between two of them is noticed.

The page of a refund or of a conversion between currencies is not known, so it is never read completely.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.transaction_details.v0001 import details, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.customer import find_receiver, read_customer
from deterministic_parser.schemas.invoice.transaction_details.v0001.fields import read_fields
from deterministic_parser.schemas.invoice.transaction_details.v0001.grid import find_fields
from deterministic_parser.schemas.invoice.transaction_details.v0001.model import TransactionDetailsData
from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Sheet, find_parts
from deterministic_parser.schemas.invoice.transaction_details.v0001.sections import (
    read_address,
    read_memo,
    read_tracking,
)
from deterministic_parser.schemas.invoice.transaction_details.v0001.top import read_gross, read_names

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping

    from deterministic_parser.schema import Document, Label
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Parts, Section

    Sections = Mapping[Label, Section]
    Readers = Mapping[Label, Callable[[Sheet, Section], None]]

ABOVE_AMOUNTS: Readers = MappingProxyType(
    {labels.BILLING_ADDRESS: read_address, labels.TRACKING: read_tracking},
)
BELOW_AMOUNTS: Readers = MappingProxyType(
    {labels.CUSTOMER: read_customer, labels.MEMO: read_memo},
)


def read(document: Document) -> None:
    """Reads the page from top to bottom. Without the gross amount, nobody knows the currency."""
    browser_lines = find_browser_lines(document.pages)
    parts = find_parts(list(map(browser_lines.leave_out, document.pages)))
    sheet = Sheet(document, parts.frame)
    browser_lines.claim(document, left=sheet.frame.left, right=sheet.frame.right)
    sections = dict(_find_sections(parts))
    receiver = find_receiver(sections.get(labels.CUSTOMER))
    names = read_names(document, parts, receiver)
    fields = find_fields(parts)
    note = read_fields(sheet, fields, names)
    _read_texts(sheet, sections, ABOVE_AMOUNTS)
    paid = read_gross(sheet, fields)
    if paid:
        details.read_amounts(sheet, sections, paid, note)
    _read_texts(sheet, sections, BELOW_AMOUNTS)


def _read_texts(sheet: Sheet, sections: Sections, readers: Readers) -> None:
    """Reads some of the sections that have no amounts."""
    for label, read_section in readers.items():
        section = sections.get(label)
        if section:
            read_section(sheet, section)


def _find_sections(parts: Parts) -> Iterator[tuple[Label, Section]]:
    """Finds the known sections that stand in their order."""
    waiting = list(labels.SECTIONS)
    for section in parts.sections:
        text = section.heading.text
        known = [label for label in waiting if label.is_known(text)]
        if known:
            waiting = waiting[waiting.index(known[0]) + 1 :]
            yield known[0], section


SCHEMA = Schema(model=TransactionDetailsData, read=read, labels=labels.LABELS)
