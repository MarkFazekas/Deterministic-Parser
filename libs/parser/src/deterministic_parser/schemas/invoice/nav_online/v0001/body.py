"""Finds the items and the summary on all pages."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.nav_online.v0001.frame import follows
from deterministic_parser.schemas.invoice.nav_online.v0001.header import find_header
from deterministic_parser.schemas.invoice.nav_online.v0001.summary import find_summary, find_title
from deterministic_parser.schemas.invoice.nav_online.v0001.table import find_rows

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.frame import Step
    from deterministic_parser.schemas.invoice.nav_online.v0001.header import Header
    from deterministic_parser.schemas.invoice.nav_online.v0001.sheet import Sheet
    from deterministic_parser.schemas.invoice.nav_online.v0001.summary import Summary
    from deterministic_parser.schemas.invoice.nav_online.v0001.table import Row

# From the last line at the top of a later page to what follows it.
TO_HEADER = (22, 23)
TO_SUMMARY = (20.5, 21.5)
# From a header to the summary, if there are no items.
WITHOUT_ITEMS = (23, 24.5)


class Page(NamedTuple):
    """What one page has of them."""

    header: Header | None
    rows: Sequence[Row]
    summary: Summary | None


class Body(NamedTuple):
    """The table with all its headers, and the summary below it."""

    headers: Sequence[Header]
    rows: Sequence[Row]
    summary: Summary | None

    def list_labels(self) -> Iterator[Text]:
        """Lists the labels."""
        for header in self.headers:
            yield from header.labels
        if self.summary:
            yield from self.summary.list_labels()


def find_body(first: Header, sheets: Sequence[Sheet]) -> Body:
    """Finds the parts from the first header on. The summary is only on the last page."""
    pages = [_find_page(sheets[0], first)]
    for sheet in sheets[1:]:
        header = _find_repeated(first, sheet)
        pages += (_find_page(sheet, header),)
    return Body(
        headers=[page.header for page in pages if page.header],
        rows=[row for page in pages for row in page.rows],
        summary=pages[-1].summary,
    )


def _find_page(sheet: Sheet, header: Header | None) -> Page:
    """Finds the parts below a header. A page without one has no items."""
    start = header.lines[-1].bottom if header else 0
    lines = sheet.body.within(top=start).lines
    end = find_title(lines)
    rows = find_rows(header, lines[:end]) if header else ()
    below = lines[end:]
    if below and _is_near(sheet, header, rows, below[0]):
        return Page(header, rows, find_summary(below))
    return Page(header, rows, None)


def _find_repeated(first: Header, sheet: Sheet) -> Header | None:
    """Finds the header at the top of a later page, which has none if only the summary is on it."""
    header = find_header(sheet.body)
    if header is None or not first.is_repeated_by(header):
        return None
    return header if _is_below(sheet, header.lines[0], TO_HEADER) else None


def _is_near(sheet: Sheet, header: Header | None, rows: Sequence[Row], title: Text) -> bool:
    """Tells whether the summary stands right below what is above it."""
    if rows:
        return rows[-1].leads_to(title)
    if header:
        return follows(header.lines[-1], title, WITHOUT_ITEMS)
    return _is_below(sheet, title, TO_SUMMARY)


def _is_below(sheet: Sheet, line: Text, step: Step) -> bool:
    """Tells whether a line is the first one below the top of a page."""
    above = sheet.top
    return bool(above) and follows(above[-1], line, step)
