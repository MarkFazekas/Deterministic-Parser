"""Reads the invoices, proformas and credit notes of the billing service szamlazz-hu.

From top to bottom: the seller beside its bank, a title at the right, the buyer beside the details of the payment, a
table that can go on on the next pages, its sums, the amount to pay, a comment, and the contacts of the seller. The
documents are printed in the language of the seller, so the places tell what a text is, and the sums prove it.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.buyer import read_buyer
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.closing import read_table, read_totals, understand_closing
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.comment import measure_bodies, read_comment
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.contacts import read_contacts
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.details import read_details
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.footer import read_notes
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.model import SzamlazzHuData
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.parts import Parts, find_parts
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.title import check_kind, read_number, read_title
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.top import read_bank, read_seller, repeat_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Reads the document from top to bottom."""
    parts = find_parts(document)
    reader = Reader(document, is_foreign=document.is_foreign(parts.list_labels()))
    read_notes(reader, parts.pages)
    read_contacts(reader, parts.pages)
    kind = read_title(reader, parts.top)
    number = read_number(reader, parts.top)
    _read_people(reader, parts)
    read_details(reader, parts.details)
    _read_table(reader, parts, kind)
    if kind and parts.totals:
        check_kind(document, kind, number, parts.totals.money.amount)


def _read_people(reader: Reader, parts: Parts) -> None:
    read_seller(reader, parts.top)
    read_bank(reader, parts.top)
    for other in parts.repeated_tops.values():
        repeat_top(reader, parts.top, other)
    read_buyer(reader, parts.buyer)


def _read_table(reader: Reader, parts: Parts, kind: str | None) -> None:
    totals = parts.totals
    if totals is None:
        return
    closing = understand_closing(parts.table, totals)
    read_table(reader, parts.table, closing)
    read_totals(reader, closing, kind)
    tops = {1: parts.top, **parts.repeated_tops}
    read_comment(reader, totals, measure_bodies(parts.pages, tops))


SCHEMA = Schema(model=SzamlazzHuData, read=read, labels=LABELS)
