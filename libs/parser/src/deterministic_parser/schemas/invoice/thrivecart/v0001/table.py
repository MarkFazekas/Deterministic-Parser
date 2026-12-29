"""Finds the table: its headers, which are repeated on each page, and the lines below them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import find_frame
from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import AMOUNT, DESCRIPTION

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines

# From the top of the paper to the top of a repeated header.
HEADER_PLACE = 39.2


class Table(NamedTuple):
    """The headers, and all other lines from the first one on, down to the last page."""

    headers: Lines
    lines: Lines


def find_table(document: Document, frame: Frame, header: Text, page_numbers: Lines) -> Table:
    """Finds the lines below the first header."""
    tops = [page.lines[0] for page in document.pages[1:]]
    repeated = [line for line in tops if _is_repeated(frame, header, line)]
    first_page, *next_pages = document.pages
    pages = (first_page.within(top=header.bottom), *next_pages)
    others = {*repeated, *page_numbers}
    lines = [line for page in pages for line in page.lines]
    below = [line for line in lines if line not in others]
    return Table([header, *repeated], below)


def claim_headers(document: Document, table: Table) -> None:
    """Claims the labels of the columns."""
    for header in table.headers:
        description, amount = header.cells
        document.label(description, DESCRIPTION)
        document.label(amount, AMOUNT)


def _is_repeated(frame: Frame, header: Text, line: Text) -> bool:
    if line.text != header.text or find_frame(line) is None:
        return False
    if not frame.is_near(line.top, HEADER_PLACE * frame.unit):
        return False
    is_left = frame.is_near(line.left, header.left)
    return is_left and frame.is_near(line.right, header.right)
