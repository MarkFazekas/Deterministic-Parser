"""Splits the pages into the parts of the invoice, and leaves out what is repeated on every page."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import SAME_EDGE
from deterministic_parser.schemas.invoice.wise_classic.v0001.rows import find_start

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.wise_classic.v0001.header import Header

BANNER = "Send money abroad with Wise."
# In units of the usual font size, from the left edge of the first column.
BANNER_PLACE = 30.36


class Parts(NamedTuple):
    """The lines of the invoice, by their part."""

    above: Sequence[Text]
    # The lines below the header, for each page that has one.
    table: Sequence[Sequence[Text]]
    # From the first row of the totals on.
    closing: Sequence[Text]


def read_pages(document: Document, frame: Frame, header: Header) -> Parts:
    """Reads what is repeated, and finds the other parts."""
    pages = _drop_added_lines(document, frame)
    *earlier, first = pages[: header.page]
    earlier.append(first.within(bottom=header.top))
    regions = [first.within(top=header.bottom)]
    # A page without a header has only what follows the table.
    table_pages = [header.page]
    for page in pages[header.page :]:
        rest = _read_repeated_header(document, header, page)
        regions.append(page if rest is None else rest)
        if rest is not None:
            table_pages.append(page.page)
    lines = _list_lines(regions)
    start = find_start(frame, lines)
    items = _group_by_page(lines[:start], table_pages)
    return Parts(_list_lines(earlier), items, lines[start:])


def _group_by_page(lines: Sequence[Text], numbers: Sequence[int]) -> list[list[Text]]:
    return [[line for line in lines if line.page == number] for number in numbers]


def _list_lines(regions: Iterable[Text]) -> list[Text]:
    return [line for region in regions for line in region.lines]


def _drop_added_lines(document: Document, frame: Frame) -> list[Text]:
    """Leaves out the banner and the lines that a browser adds."""
    # The banner first, because it is also the same on every page.
    pages = [_read_banner(document, frame, page) for page in document.pages]
    browser_lines = find_browser_lines(pages)
    margin = SAME_EDGE * frame.unit
    left, right = frame.left - margin, frame.right + margin
    browser_lines.claim(document, left=left, right=right)
    return list(map(browser_lines.leave_out, pages))


def _read_banner(document: Document, frame: Frame, page: Text) -> Text:
    """Leaves out the advertisement at the end of a page, which a user can switch on."""
    place = frame.left + BANNER_PLACE * frame.unit
    small = filter(frame.is_small, page.lines)
    aligned = [line for line in small if frame.is_same(line.left, place)]
    banners = [line for line in aligned if line.text == BANNER]
    if not banners:
        return page
    last = banners[-1]
    document.fixed_text(last, BANNER)
    return page.pick(line for line in page.lines if line is not last)


def _read_repeated_header(document: Document, header: Header, page: Text) -> Text | None:
    """Returns what is below the header at the top of a later page, or nothing if the table has ended."""
    first = page.lines[: len(header.lines)]
    repeated = page.pick(first)
    if repeated.text != "\n".join(line.text for line in header.lines):
        return None
    document.fixed_text(repeated, repeated.text)
    return page.within(top=repeated.bottom)
