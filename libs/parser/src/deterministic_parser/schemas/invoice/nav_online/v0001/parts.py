"""Finds all parts of a document by their places, before any of them is read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.nav_online.v0001.body import Body, find_body
from deterministic_parser.schemas.invoice.nav_online.v0001.claims import split_field
from deterministic_parser.schemas.invoice.nav_online.v0001.frame import follows
from deterministic_parser.schemas.invoice.nav_online.v0001.header import find_header
from deterministic_parser.schemas.invoice.nav_online.v0001.parties import find_buyer, find_seller
from deterministic_parser.schemas.invoice.nav_online.v0001.sheet import Sheet, find_sheet
from deterministic_parser.schemas.invoice.nav_online.v0001.terms import find_terms
from deterministic_parser.schemas.invoice.nav_online.v0001.top import Top, find_top

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.parties import Party
    from deterministic_parser.schemas.invoice.nav_online.v0001.terms import Terms

# From the last line at the top of the first page to the names of the seller and the buyer.
TO_PARTIES = (26.7, 27.9)


class Parts(NamedTuple):
    """The parts of a document. What is not at its place is missing."""

    sheets: Sequence[Sheet]
    top: Top
    seller: Party | None
    buyer: Party | None
    terms: Terms | None
    body: Body

    def list_labels(self) -> Iterator[Text]:
        """Lists all texts that can be labels."""
        for part in (self.top, self.seller, self.buyer, self.terms, self.body):
            if part:
                yield from part.list_labels()
        for sheet in self.sheets:
            for field in map(split_field, sheet.footers):
                if field:
                    yield field.label


def find_parts(pages: Sequence[Text]) -> Parts:
    """Finds the parts. The first page always has the header of the table, and above it all parts but the summary."""
    sheets = [find_sheet(page) for page in pages]
    first = sheets[0]
    header = find_header(first.body)
    if header is None:
        message = "The table is not on the first page"
        raise SchemaError(message)
    above = first.body.within(bottom=header.lines[0].top)
    terms = find_terms(above.lines, header.lines[0])
    if terms:
        above = above.within(bottom=terms.start.top)
    is_near = _is_near(first.top, above.lines)
    return Parts(
        sheets=sheets,
        top=find_top(first.top),
        seller=find_seller(above) if is_near else None,
        buyer=find_buyer(above) if is_near else None,
        terms=terms,
        body=find_body(header, sheets),
    )


def _is_near(top: Sequence[Text], lines: Sequence[Text]) -> bool:
    """Tells whether the first line of the parties is as far below the top as usual."""
    if not top or not lines:
        return False
    return follows(top[-1], lines[0], TO_PARTIES)
