"""Finds the parts of a document before anything is read, because only all labels together tell the language."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.billingo.v0002.check import find_headings
from deterministic_parser.schemas.invoice.billingo.v0002.closing import split_rate
from deterministic_parser.schemas.invoice.billingo.v0002.comment import Comment, find_comment
from deterministic_parser.schemas.invoice.billingo.v0002.details import Detail, find_details, find_details_top
from deterministic_parser.schemas.invoice.billingo.v0002.labels import ACCOUNT, WITHOUT_LANGUAGE
from deterministic_parser.schemas.invoice.billingo.v0002.pages import Page, split_page
from deterministic_parser.schemas.invoice.billingo.v0002.parties import Party, find_parties
from deterministic_parser.schemas.invoice.billingo.v0002.rows import find_header
from deterministic_parser.schemas.invoice.billingo.v0002.table import Table, find_table

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billingo.entries import RowStyle


class Parts(NamedTuple):
    """The parts of a document from top to bottom."""

    pages: Sequence[Page]
    seller: Party
    buyer: Party
    details: Sequence[Detail]
    table: Table | None
    comment: Comment | None

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label. The word beside the page number tells no language."""
        yield self.pages[0].title
        for party in (self.seller, self.buyer):
            yield party.heading
            yield from (*party.name, *party.address)
            yield from (line for line in party.numbers if _tells_language(line, party.rows))
        for detail in self.details:
            yield detail.entry.label
        if self.table:
            yield from self._list_table_labels(self.table)
        if self.comment and self.comment.label:
            yield self.comment.label
            yield from self.comment.lines

    def _list_table_labels(self, table: Table) -> Iterator[Text]:
        yield from table.pages[0].header.cells
        net, *rates, total = table.totals
        yield net.label
        yield from (split_rate(rate.label)[1] for rate in rates)
        yield total.label


def find_parts(document: Document) -> Parts:
    """Finds the parts by their places."""
    pages = [split_page(page) for page in document.pages]
    first = pages[0].body
    headings = find_headings(first)
    if headings is None:
        message = "The headings of the seller and the buyer are missing"
        raise SchemaError(message)
    table = find_table(pages)
    block, details = _split_details(first.within(top=headings.bottom))
    seller, buyer = find_parties(headings, block, pages[0].design)
    return Parts(
        pages=pages,
        seller=seller,
        buyer=buyer,
        details=details,
        table=table,
        comment=find_comment(table) if table else None,
    )


def _split_details(below: Text) -> tuple[Text, Sequence[Detail]]:
    """Splits what is below the headings into the block of the parties, and the details between it and the table."""
    header = find_header(below)
    head = below.within(bottom=header.top) if header else below
    top = find_details_top(head)
    if top is None:
        return head, ()
    details = find_details(head.within(top=top))
    return head.within(bottom=top), details


def _tells_language(line: Text, rows: RowStyle) -> bool:
    """Tells whether a line can show that the language is known. Many languages have the word "bank" in their labels."""
    label = rows.find_label(line)
    if label is None:
        return True
    if any(known.is_known(label.text) for known in WITHOUT_LANGUAGE):
        return False
    return label.search(r"^BANK\s") is None or ACCOUNT.is_known(label.text)
