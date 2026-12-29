"""Reads the invoices and credit notes of Invoice / alza.

From top to bottom: a title, the seller, the details beside the buyer, a table that can go on on the next pages, its
sum, the amount to pay beside the VAT summary, codes and identifiers of the products, offers, and the terms. The
documents are printed in the language of the buyer, so the places tell what a text is, and the sums prove it.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.alza.v0001 import labels
from deterministic_parser.schemas.invoice.alza.v0001.buyer import read_buyer
from deterministic_parser.schemas.invoice.alza.v0001.closing import read_closing, understand_closing
from deterministic_parser.schemas.invoice.alza.v0001.details import read_details
from deterministic_parser.schemas.invoice.alza.v0001.ending import read_ending
from deterministic_parser.schemas.invoice.alza.v0001.footer import check_last_page, read_footers
from deterministic_parser.schemas.invoice.alza.v0001.model import AlzaData
from deterministic_parser.schemas.invoice.alza.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader
from deterministic_parser.schemas.invoice.alza.v0001.seller import read_seller
from deterministic_parser.schemas.invoice.alza.v0001.title import check_kind, read_subtitle, read_title

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.alza.v0001.parts import Parts


def read(document: Document) -> None:
    """Reads the document from top to bottom."""
    parts = find_parts(document)
    is_foreign = document.is_foreign(parts.list_labels())
    reader = Reader(document, is_foreign=is_foreign, unknown_messages=[])
    kind = read_title(reader, parts.top)
    read_subtitle(reader, parts.top)
    read_seller(reader, parts.seller)
    read_details(reader, parts.details)
    reader.claim(parts.top.buyer_label, labels.BUYER)
    read_buyer(reader, parts.buyer)
    has_terms = _read_table(reader, parts, kind)
    read_footers(reader, parts.footers)
    check_last_page(reader, parts.footers, has_terms=has_terms)


def _read_table(reader: Reader, parts: Parts, kind: str | None) -> bool:
    """Reads the table with its sums and all below it, and tells whether the terms are there. Without the sums, nothing there has a place."""
    totals = parts.totals
    if totals is None:
        return False
    read_closing(reader, parts.table, understand_closing(parts.table, totals))
    has_terms = read_ending(reader, totals)
    if kind:
        check_kind(reader, kind, totals.total.money.amount, parts.details)
    return has_terms


SCHEMA = Schema(model=AlzaData, read=read, labels=labels.LABELS)
