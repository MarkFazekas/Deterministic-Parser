"""Finds the parts of a document before anything is read, because only all labels together tell the language."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.check import find_header
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.details import DETAILS_LEFT, Detail, find_details
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.footer import Page, split_pages
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.table import Table, find_table
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.title import list_title_words
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.top import Top, find_top
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.totals import Totals, find_totals

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines


class Parts(NamedTuple):
    """The parts of a document from top to bottom."""

    pages: Sequence[Page]
    # That of the first page.
    top: Top
    # Those of the other pages, by the number of the page.
    repeated_tops: Mapping[int, Top]
    buyer: Lines
    details: Sequence[Detail]
    table: Table
    totals: Totals | None

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label. The word before the page number is the same in several languages."""
        yield from list_title_words(self.top)
        for block in self.top[1:]:
            yield from block
        yield from self.buyer
        yield from self.table.sentences
        yield from self.pages[0].contacts
        yield from (detail.label for detail in self.details)
        yield from self.table.headers[0].cells
        if self.totals:
            yield from self.totals.list_labels()


def find_parts(document: Document) -> Parts:
    """Finds the parts by their places."""
    pages = split_pages(document.pages)
    first = pages[0].body
    header, top = find_header(first), find_top(first)
    if header is None or top is None:
        message = "The title or the header of the table is not on the first page"
        raise SchemaError(message)
    above = first.within(top=top.bottom, bottom=header.top)
    left, right = above.cut_before(DETAILS_LEFT)
    tops = _find_other_tops(pages)
    table = find_table(list(_cut_bodies(pages, tops)), header)
    return Parts(
        pages=pages,
        top=top,
        repeated_tops=tops,
        buyer=left.lines,
        details=find_details(right.lines),
        table=table,
        totals=find_totals(table, header),
    )


def _find_other_tops(pages: Sequence[Page]) -> Mapping[int, Top]:
    tops = {}
    for page in pages[1:]:
        top = find_top(page.body)
        if top:
            tops[page.number.page] = top
    return tops


def _cut_bodies(pages: Sequence[Page], tops: Mapping[int, Top]) -> Iterator[Text]:
    for page in pages:
        top = tops.get(page.number.page)
        yield page.body.within(top=top.bottom) if top else page.body
