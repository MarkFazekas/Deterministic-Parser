"""Finds the places of the buyer and of the table, between which the other parts are."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.hotmart.v0001.frame import CONTENT_END, LEFT, SAME_EDGE
from deterministic_parser.schemas.invoice.hotmart.v0001.parties import find_buyer
from deterministic_parser.schemas.invoice.hotmart.v0001.table import find_header

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Frame, Heading


class Parts(NamedTuple):
    """The lines of the invoice, by their part."""

    # The seller and the numbers of the document stand side by side.
    beside: Sequence[Text]
    buyer: Sequence[Text]
    header: Text
    below: Sequence[Text]


def split_document(document: Document, heading: Heading) -> Parts:
    """Finds the lines of each part on all pages, from the title on."""
    frame, title = heading
    lines = _list_lines(document, frame)
    place = find_header(frame, lines)
    header, *below = lines[place:]
    # What stands above the title or beside it is no part of the invoice.
    above = [line for line in lines[:place] if _is_after(title, line)]
    buyer = find_buyer(frame, above)
    if buyer is None:
        message = "The label of the buyer is missing"
        raise SchemaError(message)
    return Parts(above[:buyer], above[buyer:], header, below)


def _is_after(title: Text, line: Text) -> bool:
    return (line.page, line.top) > (title.page, title.top)


def _list_lines(document: Document, frame: Frame) -> list[Text]:
    """Lists the lines of all pages without those that a browser adds."""
    browser_lines = find_browser_lines(document.pages)
    left = frame.place(LEFT - SAME_EDGE)
    right = frame.place(CONTENT_END + SAME_EDGE)
    browser_lines.claim(document, left=left, right=right)
    pages = map(browser_lines.leave_out, document.pages)
    return [line for page in pages for line in page.lines]
