"""Reads the invoices, proformas and corrections of the billing service billingo.

From top to bottom: a title with the number of the document, the seller beside the buyer, the dates beside the payment
method, the total in large letters, a table that can go on on the next pages, its totals, a comment and a slanted stamp.
The documents are printed in the language of the seller, so the places tell what a text is, and the sums prove it.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.billingo.footers import read_footers
from deterministic_parser.schemas.invoice.billingo.reader import Reader
from deterministic_parser.schemas.invoice.billingo.v0001 import labels
from deterministic_parser.schemas.invoice.billingo.v0001.closing import read_table, read_totals, understand_closing
from deterministic_parser.schemas.invoice.billingo.v0001.comment import read_comment
from deterministic_parser.schemas.invoice.billingo.v0001.details import read_details
from deterministic_parser.schemas.invoice.billingo.v0001.model import BillingoData
from deterministic_parser.schemas.invoice.billingo.v0001.parties import read_parties
from deterministic_parser.schemas.invoice.billingo.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.billingo.v0001.title import check_kind, read_heading

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.billingo.comment import Comment
    from deterministic_parser.schemas.invoice.billingo.v0001.table import Table


def read(document: Document) -> None:
    """Reads the document from top to bottom."""
    parts = find_parts(document)
    is_foreign = document.is_foreign(parts.list_labels())
    reader = Reader(document, is_foreign, labels.STATUS)
    first, *others = parts.pages
    footers = [page.footer for page in parts.pages]
    read_footers(reader, footers, labels.PAGE, labels.CLEAR_LABELS)
    kind, number = read_heading(document, first)
    for other in others:
        reader.repeat(first.head, other.head)
    read_parties(reader, parts.seller, parts.buyer)
    read_details(reader, parts.details, kind)
    table = parts.table
    if table is None:
        return
    _read_table(reader, table, parts.comment)
    if kind:
        check_kind(document, kind, number, table.money.amount)


def _read_table(reader: Reader, table: Table, comment: Comment | None) -> None:
    closing = understand_closing(table)
    read_table(reader, table, closing)
    read_totals(reader, table, closing)
    if comment:
        read_comment(reader, comment)


SCHEMA = Schema(model=BillingoData, read=read, labels=labels.LABELS)
