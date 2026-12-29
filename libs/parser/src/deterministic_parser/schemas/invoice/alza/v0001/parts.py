"""Finds the parts of the layout by their places."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.alza.v0001.buyer import BUYER_LEFT, Buyer, find_buyer
from deterministic_parser.schemas.invoice.alza.v0001.check import find_header, find_title
from deterministic_parser.schemas.invoice.alza.v0001.details import Details, find_details, split_row
from deterministic_parser.schemas.invoice.alza.v0001.footer import FOOTER_TOP, Footer, find_footer
from deterministic_parser.schemas.invoice.alza.v0001.frame import LEFT, is_near
from deterministic_parser.schemas.invoice.alza.v0001.seller import Seller, find_seller
from deterministic_parser.schemas.invoice.alza.v0001.table import Table, find_table
from deterministic_parser.schemas.invoice.alza.v0001.title import WORDS
from deterministic_parser.schemas.invoice.alza.v0001.totals import Totals, find_totals

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Entry

SUBTITLE_TOP = 55
SELLER_TOP = 72


class Top(NamedTuple):
    """The title, the sentence below it, and the row that repeats the kind of the document."""

    title: Text
    subtitle: Text
    kind: Entry
    # Above the name of the buyer.
    buyer_label: Text


class Parts(NamedTuple):
    """All parts of a document."""

    top: Top
    seller: Seller
    details: Details
    buyer: Buyer
    table: Table
    totals: Totals | None
    footers: Sequence[Footer]

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label. The title counts too, but not the number in it."""
        title = self.top.title.search(f"^{WORDS}")
        if title:
            yield title
        yield from (self.top.kind.label, self.top.buyer_label)
        yield from self.seller.list_labels()
        yield from self.details.list_labels()
        yield from self.buyer.list_labels()
        yield from self.table.headers[0].values()
        if self.totals:
            yield from self.totals.list_labels()
        yield from self.footers[0].list_labels()


def find_parts(document: Document) -> Parts:
    """Finds all parts, and fails if one is missing without which nothing else has a place."""
    pages = document.pages
    header = find_header(pages[0])
    title = find_title(pages[0])
    if header is None or title is None:
        message = "The title or the table is missing"
        raise SchemaError(message)
    above = pages[0].within(bottom=header.top)
    row = _find_kind(above)
    below = above.within(top=row.top).leave_out(row)
    left, right = below.cut_before(BUYER_LEFT)
    table = find_table([page.within(bottom=FOOTER_TOP) for page in pages], header)
    return Parts(
        top=_find_top(title, above, row),
        seller=find_seller(above.within(top=SELLER_TOP, bottom=row.top)),
        details=find_details(left, row.top),
        buyer=find_buyer(right, row.top),
        table=table,
        totals=find_totals(table),
        footers=list(map(find_footer, pages)),
    )


def _find_top(title: Text, above: Text, row: Text) -> Top:
    kind, buyer_label = row.cut_before(BUYER_LEFT)
    subtitle = above.within(top=SUBTITLE_TOP, bottom=SELLER_TOP)
    return Top(title, subtitle, split_row(kind), buyer_label)


def _find_kind(above: Text) -> Text:
    """Finds the row with the kind of the document and the heading of the buyer."""
    for line in above.within(top=SELLER_TOP).lines:
        last = line.cells[-1]
        if is_near(line.left, LEFT) and is_near(last.left, BUYER_LEFT):
            return line
    message = "The row with the kind of the document is missing"
    raise SchemaError(message)
