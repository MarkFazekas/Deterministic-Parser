"""Reads the invoices that The Shift Network prints from its order page.

From top to bottom: the title above a box with the dates and the number, the seller and the buyer, a table with the
purchases, one with the payments, one with the payments due, and how to reach the shop. All tables are always there and
may continue on the next pages.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.shift_network.v0001.box import read_box, split_box
from deterministic_parser.schemas.invoice.shift_network.v0001.closing import read_closing
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import LABELS, TITLE, Labels, is_any_known
from deterministic_parser.schemas.invoice.shift_network.v0001.model import ShiftNetworkData
from deterministic_parser.schemas.invoice.shift_network.v0001.pages import split_document
from deterministic_parser.schemas.invoice.shift_network.v0001.parties import read_parties
from deterministic_parser.schemas.invoice.shift_network.v0001.sections import split_sections
from deterministic_parser.schemas.invoice.shift_network.v0001.tables import find_tables, read_tables

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.shift_network.v0001.pages import Parts
    from deterministic_parser.schemas.invoice.shift_network.v0001.tables import Tables


def read(document: Document) -> None:
    """Finds all parts first, because the amounts tell whether an unknown language is certain enough."""
    parts = split_document(document)
    heading = parts.heading
    tables = find_tables(heading.frame, split_sections(document, heading, parts.tables))
    labels = Labels(document, is_foreign=_is_foreign(parts, tables))
    read_tables(document, labels, tables)
    _read_top(document, labels, parts)
    total, *_, balance = tables.totals
    derive_currency(document, tables.totals.currency.symbol, total.label.page)
    read_closing(document, heading.frame, balance.label, parts.closing)
    for mistake in tables.mistakes:
        document.warn("amounts_do_not_add_up", mistake)


def _read_top(document: Document, labels: Labels, parts: Parts) -> None:
    """Reads what is above the first table."""
    heading = parts.heading
    labels.claim(heading.title, TITLE)
    box, others = split_box(heading, parts.top)
    read_box(document, labels, heading, box)
    read_parties(document, labels, heading, others)


def _is_foreign(parts: Parts, tables: Tables) -> bool:
    """Tells whether no label is known, while the amounts say for certain what the rows are."""
    heading = parts.heading
    above = (heading.title, heading.labels, *parts.top)
    texts = [*above, *tables.label_texts, *parts.closing]
    is_certain = tables.totals.is_telling and not tables.mistakes
    return is_certain and not is_any_known(texts)


SCHEMA = Schema(model=ShiftNetworkData, read=read, labels=LABELS)
