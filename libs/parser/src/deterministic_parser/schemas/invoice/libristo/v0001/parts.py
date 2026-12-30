"""Finds all parts of a document, before anything of it is read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.closing import find_closing
from deterministic_parser.schemas.invoice.libristo.v0001.find_table import find_header, find_rows
from deterministic_parser.schemas.invoice.libristo.v0001.find_top import find_top
from deterministic_parser.schemas.invoice.libristo.v0001.frame import THANKS_TOP, find_thanks
from deterministic_parser.schemas.invoice.libristo.v0001.packing import find_packing

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.closing import Closing
    from deterministic_parser.schemas.invoice.libristo.v0001.find_table import Header, Rows
    from deterministic_parser.schemas.invoice.libristo.v0001.find_top import Top
    from deterministic_parser.schemas.invoice.libristo.v0001.packing import Packing

    type Region = tuple[Text, Header | None]


class Parts(NamedTuple):
    """The parts from top to bottom."""

    top: Top
    packing: Packing | None
    # Where the table or the bottom of the first page starts.
    end: float
    rows: Rows
    # It has to stand on the last page.
    closing: Closing | None
    # The sentence at the bottom of each page.
    thanks: Sequence[Text | None]

    def list_labels(self) -> Iterator[Text | None]:
        """Lists the texts that may be labels, except those of the last rows and those around a value."""
        yield from self.top.list_labels()
        yield from self.thanks
        for header in self.rows.headers:
            yield from header
        if self.closing:
            yield from self.closing.list_labels()


def find_parts(pages: Sequence[Text]) -> Parts:
    """Finds the parts by their places."""
    first, last = pages[0], pages[-1]
    packing = find_packing(first)
    header = find_header(first)
    end = header.name.top if header else THANKS_TOP
    closing = find_closing(last)
    return Parts(
        top=find_top(first, packing.goods.top if packing else end),
        packing=packing,
        end=end,
        rows=find_rows(_find_regions(pages, closing.top if closing else THANKS_TOP)),
        closing=closing,
        thanks=list(map(find_thanks, pages)),
    )


def _find_regions(pages: Sequence[Text], last_end: float) -> Iterator[Region]:
    """Cuts from each page what stands between the header of the table and the summary or the bottom."""
    for page in pages:
        end = last_end if page == pages[-1] else THANKS_TOP
        header = find_header(page)
        start = header.bottom if header else end
        yield page.within(top=start, bottom=end), header
