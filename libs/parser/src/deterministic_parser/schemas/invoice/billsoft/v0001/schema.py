"""Reads the invoices and proformas of an online billing program, in any language.

From top to bottom: the title, a box for the seller and one for the customer, a row of terms, the items and a summary. A
file holds the same document several times, as numbered copies. The first copy is read, and the others are compared with it.

The originals are in another language than the samples. So the schema finds everything by its place and its form first,
and then asks whether the language is known. If it is, each label must have a known wording. If it is not, the order,
the forms of the numbers and the dates, and the sums must tell what each text is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.billsoft.v0001.body import Body, find_body
from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims
from deterministic_parser.schemas.invoice.billsoft.v0001.copies import Copies, arrange, read_copies
from deterministic_parser.schemas.invoice.billsoft.v0001.items import split_names
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import LABELS, PROFORMA
from deterministic_parser.schemas.invoice.billsoft.v0001.model import BillsoftData
from deterministic_parser.schemas.invoice.billsoft.v0001.parties import list_labels, read_parties
from deterministic_parser.schemas.invoice.billsoft.v0001.reading import read_body
from deterministic_parser.schemas.invoice.billsoft.v0001.sentences import (
    check_kind,
    read_closing_note,
    read_program,
    read_title,
    read_total_in_words,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import find_sheet
from deterministic_parser.schemas.invoice.billsoft.v0001.terms import read_terms

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Document, Text


def read(document: Document) -> None:
    """Finds all parts first, because their labels together tell whether the language is known."""
    copies = arrange([find_sheet(page) for page in document.pages])
    if not copies.by_number:
        message = "No page has all parts of the layout"
        raise SchemaError(message)
    sheets = copies.first
    first = sheets[0]
    body = find_body(sheets)
    claims = Claims(document, _list_labels(document, copies, body))
    kind = read_title(document, first.title)
    read_copies(claims, copies)
    read_parties(claims, first)
    read_terms(claims, first)
    read_program(claims, first.foot)
    total = read_body(claims, body)
    if body.summary and total is not None:
        check_kind(document, first.title, kind, total)
        if body.summary.words:
            read_total_in_words(claims, body.summary.words)
        if body.summary.closing:
            read_closing_note(claims, body.summary.closing, kind)


def _list_labels(document: Document, copies: Copies, body: Body) -> Iterator[Text]:
    """Lists all texts that can be labels, but not a title that is the same in many languages."""
    first = copies.first[0]
    if first.title and not PROFORMA.is_known(first.title.text):
        yield first.title
    yield from copies.list_labels()
    yield from (*list_labels(first), *first.terms)
    yield from body.list_labels()
    names = split_names(document.pages, body.rows)
    yield from (name.label for name in names if name.label)


SCHEMA = Schema(model=BillsoftData, read=read, labels=LABELS)
