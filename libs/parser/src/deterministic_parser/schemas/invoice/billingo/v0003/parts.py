"""Finds the parts of a document before anything is read, because only all labels together tell the language."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.billingo.closing import split_rate
from deterministic_parser.schemas.invoice.billingo.parties import Party, find_parties
from deterministic_parser.schemas.invoice.billingo.v0003.check import find_headings
from deterministic_parser.schemas.invoice.billingo.v0003.comment import find_comment
from deterministic_parser.schemas.invoice.billingo.v0003.details import Details, find_details, find_details_labels
from deterministic_parser.schemas.invoice.billingo.v0003.labels import PARTY_LABELS, is_shared
from deterministic_parser.schemas.invoice.billingo.v0003.pages import Page, measure_flow, split_page
from deterministic_parser.schemas.invoice.billingo.v0003.parties import STYLE
from deterministic_parser.schemas.invoice.billingo.v0003.rows import find_header
from deterministic_parser.schemas.invoice.billingo.v0003.table import Table, find_table

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billingo.comment import Comment


class Parts(NamedTuple):
    """The parts of a document from top to bottom."""

    pages: Sequence[Page]
    seller: Party
    buyer: Party
    details: Details
    table: Table | None
    comment: Comment | None

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label and can show that the language is known."""
        for text in self._list_texts():
            if not is_shared(text):
                yield text

    def _list_texts(self) -> Iterator[Text]:
        """Lists every text that may be a label. The word beside the page number tells no language."""
        yield self.pages[0].title
        for party in (self.seller, self.buyer):
            yield from party.list_texts(PARTY_LABELS)
        for entry in self.details.entries:
            yield entry.label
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
    block, details = _split_head(first.within(top=headings.bottom))
    seller, buyer = find_parties(headings, block, STYLE)
    return Parts(
        pages=pages,
        seller=seller,
        buyer=buyer,
        details=details,
        table=table,
        comment=find_comment(table, measure_flow(pages)) if table else None,
    )


def _split_head(head: Text) -> tuple[Text, Details]:
    """Splits what stands between the headings and the table into the seller and the buyer, and the details."""
    header = find_header(head)
    if header:
        head = head.within(bottom=header.top)
    line = find_details_labels(head)
    if line is None:
        return head, Details(())
    details = find_details(line, head.within(top=line.bottom))
    return head.within(bottom=line.top), details
