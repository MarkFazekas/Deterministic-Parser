"""Reads the phone bills of Netfone, in any language.

From top to bottom: the seller, the buyer and the address for the mail, six cells with the numbers and the dates, the
items below their contract, phone number and group, the totals and a few notes.

The originals are in another language than the samples. So the schema finds everything by its place and its form first,
and then asks whether the language is known. If it is, each label must have a known wording. If it is not, the order,
the forms of the numbers and the dates, and the sums must tell what each text is.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.netfone.v0001.body import Body, find_body
from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims
from deterministic_parser.schemas.invoice.netfone.v0001.head import (
    claim_repeated_headers,
    list_head_labels,
    read_heads,
    read_title,
)
from deterministic_parser.schemas.invoice.netfone.v0001.labels import CUSTOMER_NUMBER, LABELS
from deterministic_parser.schemas.invoice.netfone.v0001.model import NetfoneData
from deterministic_parser.schemas.invoice.netfone.v0001.parties import Parties, find_parties, read_parties
from deterministic_parser.schemas.invoice.netfone.v0001.reading import read_body
from deterministic_parser.schemas.invoice.netfone.v0001.sheet import Sheet, find_sheet
from deterministic_parser.schemas.invoice.netfone.v0001.terms import Terms, find_terms, read_terms

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Text


class Parts(NamedTuple):
    """All parts of a document. They are found first, because their labels together tell whether the language is known."""

    sheets: Sequence[Sheet]
    terms: Terms | None
    parties: Parties
    body: Body

    def list_labels(self) -> Iterator[Text]:
        """Lists all texts that can be labels."""
        yield from list_head_labels(self.sheets)
        yield from self.parties.list_labels()
        if self.terms:
            yield from self.terms.labels
        yield from self.body.list_labels()


def read(document: Document) -> None:
    """Reads each part, and warns about those that every known document has."""
    parts = _find_parts(document)
    claims = Claims(document, parts.list_labels())
    first = parts.sheets[0]
    read_title(document, first.title)
    terms = parts.terms
    read_heads(claims, parts.sheets, terms.find(CUSTOMER_NUMBER) if terms else None)
    read_parties(claims, parts.parties)
    empty = list(read_terms(claims, terms)) if terms else ["cells above the table"]
    claim_repeated_headers(claims, parts.sheets)
    read_body(claims, parts.body)
    empty += _list_missing(parts)
    if empty:
        message = "These parts are empty or missing, although every known document has them"
        document.warn("part_missing", f"{message}: {', '.join(empty)}.")


def _find_parts(document: Document) -> Parts:
    sheets = list(filter(None, map(find_sheet, document.pages)))
    header = sheets[0].header if sheets else None
    if header is None:
        message = "The first page does not have the header of the table"
        raise SchemaError(message)
    above = sheets[0].above
    terms = find_terms(above, header.top.top)
    parties = find_parties(above.within(bottom=terms.top) if terms else above)
    return Parts(sheets, terms, parties, find_body(sheets))


def _list_missing(parts: Parts) -> Iterator[str]:
    seller, buyer = parts.parties
    if parts.sheets[0].title is None:
        yield "title"
    if not seller.names:
        yield "seller"
    if not buyer.names:
        yield "buyer"
    if not parts.body.table.items:
        yield "items"
    if parts.body.summary is None:
        yield "totals"


SCHEMA = Schema(model=NetfoneData, read=read, labels=LABELS)
