"""Reads the last line of each page, and the contacts beside the legal text, which may continue on the next page."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.spacing import drop_crowded
from deterministic_parser.schemas.text_flow import Body, TextFlow
from deterministic_parser.schemas.transaction_statement.card_payment.v0001.frame import MARGIN, Frame, is_near

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.transaction_statement.card_payment.v0001.transaction import Table

# In units of the usual font size.
# From the left edge of the contacts to that of the legal text.
CONTACTS_WIDTH = 12.45
NARROWEST_GAP = 0.1
# The last line of the contacts or the legal text stands at the bottom of the page, as far above the last line as this,
SMALLEST_SPACE = 1.2
LARGEST_SPACE = 2.2
# or at the top of a page after that of the table.
TOP = 8
# Text on a page after the first one starts here, unless a header is repeated. The table ends above the last line of the
# page by more than this.
BODY_TOP = 6
BODY_SPACE = 1
# A line of the usual size that is nearer to the last line than this could be the start of the copyright line.
COPYRIGHT_SPACE = 1.6
PARAGRAPH_DISTANCE = 2.5
# From the last line of the table to the contacts or the legal text, if the page is full.
BLOCK_DISTANCE = 4
# The column right of the QR image. A short text there starts at the top of the image, whose bottom is at the usual
# place, so the text itself ends further above the last line. The distance is from its top to the bottom of that line.
BESIDE_PICTURE = 58.08
PICTURE_DISTANCE = 5.5


class Page(NamedTuple):
    """The lines of a page above its last line, and the last line with the number of the page."""

    lines: Sequence[Text]
    last: Text
    number: Text


def split_pages(frame: Frame, pages: Sequence[Text]) -> list[Page]:
    """Takes the last line of each page apart from the others."""
    page_count = len(pages)
    return [_split_page(frame, page, page_count) for page in pages]


def _split_page(frame: Frame, page: Text, page_count: int) -> Page:
    """Finds the last line, which ends with the number of the page and the number of all pages."""
    pattern = rf"\D*\b{page.page}\D+{page_count}\b\D*"
    lines = page.lines
    for index in reversed(range(len(lines))):
        line = lines[index]
        number = line.cells[-1]
        is_at_the_end = frame.is_same(number.right, frame.right)
        if is_at_the_end and re.fullmatch(pattern, number.text):
            return Page(lines[:index], line, number)
    message = f"The number of page {page.page} is missing"
    raise SchemaError(message)


def add_flow(frame: Frame, pages: Sequence[Page], header: Text) -> Frame:
    """Adds to the frame where the text can go on: below the header that a page repeats, and above its last line."""
    bodies = {}
    usual_top = BODY_TOP * frame.unit
    space = BODY_SPACE * frame.unit
    for page in pages:
        # A header that is not repeated stands below other text, such as a long address.
        later = page.lines if page.last.page > header.page else ()
        repeated = [line.bottom for line in later if line.text == header.text]
        top = max((usual_top, *repeated))
        bottom = page.last.top - space
        bodies[page.last.page] = Body(top, bottom)
    return Frame(frame.right, frame.unit, TextFlow(bodies))


def read_last_lines(document: Document, frame: Frame, pages: Sequence[Page]) -> None:
    """Reads the copyright line, once if it is the same on every page, and the numbers of the pages."""
    wordings: list[str] = []
    for page in pages:
        line = page.last.cells[0]
        is_apart = line.right <= page.number.left
        if not is_apart or not frame.is_in(line, MARGIN):
            continue
        if line.text in wordings:
            document.fixed_text(line, line.text)
        else:
            wordings.append(line.text)
            document.variable_text("copyright", line)
    numbers = [last.number for last in pages]
    document.variable_text("page_numbers", *numbers)


def read_closing(
    document: Document,
    frame: Frame,
    pages: Sequence[Page],
    table: Table,
    lines: Sequence[Text],
) -> None:
    """Reads the contacts and the legal text, if all lines below the table are where they must be."""
    header_page = table.header.page
    for page in pages:
        number = page.number.page
        found = [line for line in lines if line.page == number]
        if found and not _is_at_the_place(frame, page, found, is_later=number > header_page):
            return
    are_connected = _are_connected(frame, lines)
    if not lines or not are_connected:
        return
    above = table.lines[-1] if table.lines else table.header
    if frame.flow.can_start(above, lines, BLOCK_DISTANCE * frame.unit):
        _read_columns(document, frame, lines)


def _is_at_the_place(frame: Frame, page: Page, lines: Sequence[Text], *, is_later: bool) -> bool:
    """Tells whether lines of one page stand together where the contacts and the legal text are.

    Otherwise other text is among them, and nobody can tell which one. `is_later` means a page after that of the table.
    """
    if not _are_connected(frame, lines):
        return False
    first, last = lines[0], lines[-1]
    space = page.last.bottom - last.bottom
    is_like_copyright = frame.is_usual(last) and frame.is_in(last, MARGIN)
    smallest = COPYRIGHT_SPACE if is_like_copyright else SMALLEST_SPACE
    if space < smallest * frame.unit:
        return False
    if is_later and first.top <= TOP * frame.unit:
        return True
    return space <= LARGEST_SPACE * frame.unit or _is_beside_picture(frame, page, first)


def _are_connected(frame: Frame, lines: Sequence[Text]) -> bool:
    pairs = pairwise(lines)
    return all(is_near(frame, *pair, PARAGRAPH_DISTANCE) for pair in pairs)


def _is_beside_picture(frame: Frame, page: Page, first: Text) -> bool:
    distance = page.last.bottom - first.top
    return frame.is_in(first, BESIDE_PICTURE) and distance <= PICTURE_DISTANCE * frame.unit


def _read_columns(document: Document, frame: Frame, lines: Sequence[Text]) -> None:
    left = min(line.left for line in lines)
    if all(_is_legal_text(frame, line, left) for line in lines):
        document.variable_text("legal_notice", *drop_crowded(lines))
        return
    edge = left + CONTACTS_WIDTH * frame.unit
    contacts = []
    legal_text = []
    for line in lines:
        contact, legal_line = frame.split(line, edge)
        is_contact = _is_clean(frame, contact, left, edge)
        if is_contact and _is_clean(frame, legal_line, edge, frame.right):
            contacts.append(contact)
            legal_text.append(legal_line)
    _read_block(document, "contacts", contacts)
    _read_block(document, "legal_notice", legal_text)


def _read_block(document: Document, name: str, lines: Iterable[Text]) -> None:
    filled = list(filter(None, lines))
    document.variable_text(name, *drop_crowded(filled))


def _is_legal_text(frame: Frame, line: Text, left: float) -> bool:
    """Tells whether a line can be legal text without contacts beside it, which start with a line of the usual size."""
    return frame.is_small(line) and _is_single(frame, line, left)


def _is_clean(frame: Frame, part: Text, left: float, right: float) -> bool:
    """Tells whether a part of a line is one text that starts at the left edge of its column and ends in it."""
    if not part:
        return True
    # Two columns do not touch, but the text of the last one may reach the end of the page's content.
    gap = NARROWEST_GAP if right < frame.right else -NARROWEST_GAP
    end = right - gap * frame.unit
    return part.right <= end and _is_single(frame, part, left)


def _is_single(frame: Frame, part: Text, left: float) -> bool:
    return part.is_single and frame.is_same(part.left, left)
