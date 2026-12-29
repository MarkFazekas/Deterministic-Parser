"""Reads the three columns about the seller at the end of the invoice."""

from itertools import product
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import (
    end_at,
    is_block,
    is_near,
    start_at,
)
from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import CLEAR_LABELS
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import Lines

MARGINS = (37.5, 37.5)
LEFT = 39.8
MIDDLE = 305.75
RIGHT = 555.8
# The left edges of the widest possible second and third column.
SECOND_EDGE = 227.9
THIRD_EDGE = 391.5
LINE = 13.35
TOTAL_TO_FOOTER = 59.2
# From the top of the first line to the end of the paper.
FOOTER_PLACE = 79.55
# Up to this many lines start there. More lines end at the same place, and the first one moves up.
USUAL_COUNT = 4
# From the top of the last one of more lines to the end of the paper.
LAST_LINE_PLACE = 36.3
# On a new page, the space above the footer moves with it, or a part of it stays on the page before.
SPACES_ABOVE = (19.6, 33.6)
# In the numbers of the seller, "Total Bank: 17" and "VAT: 17" are usual, but not a title or an amount of the invoice.
TITLES = "Credit invoice|Invoice|Total"
NAME = r"\s*[&-]?\s*[^\W\d_]"
AMOUNT = r"\d\s*%|[€$£¥]|\b[A-Z]{3} -?\d"
OTHER_PART = rf"^(?i:{TITLES})(?!\w|{NAME})|^(?i:{TITLES}|VAT)(?!\w).*(?:{AMOUNT})"


def read_footer(document: Document, total: Text, rest: Lines) -> None:
    """Reads the lines below the total, if they stand where the layout has them."""
    if not rest:
        message = "There is nothing about the seller below the totals, so the last page may be missing."
        document.warn("part_missing", message, total.page)
    elif _is_in_its_place(document, total, rest):
        _read_columns(document, rest)


def _read_columns(document: Document, rest: Lines) -> None:
    page = document.pages[rest[0].page - 1]
    lines = [line for line in rest if line.page == page.page]
    region = page.pick(lines)
    left, others = region.cut_before(SECOND_EDGE)
    middle, right = others.cut_before(THIRD_EDGE)
    top = rest[0].top
    seller = _take_block(left, top)
    if start_at(seller, LEFT):
        read_free_text(document, "seller", seller, clear=CLEAR_LABELS)
    contact = _take_block(middle, top)
    if contact and _is_contact(contact):
        read_free_text(document, "seller_contact", contact, clear=CLEAR_LABELS)
    _read_details(document, _take_block(right, top))


def _is_contact(lines: Lines) -> bool:
    """Tells whether the lines stand in the middle, and the last one is the end of a web or mail address."""
    middles = [(line.left + line.right) / 2 for line in lines]
    are_centered = [is_near(middle, MIDDLE) for middle in middles]
    return "." in lines[-1].text and all(are_centered)


def _read_details(document: Document, lines: Lines) -> None:
    """Reads the numbers. The seller chooses their labels, so an unknown one is no reason for a warning."""
    pairs = product(lines, CLEAR_LABELS)
    found = [line.find_words(label, any_case=True) for line, label in pairs]
    found.extend(line.search(OTHER_PART) for line in lines)
    if end_at(lines, RIGHT) and not any(found):
        document.data.read("seller_details", *lines)


def _is_in_its_place(document: Document, total: Text, lines: Lines) -> bool:
    """Tells whether the first line is at the end of the first page, right below the totals, or at the top of a page."""
    first = lines[0]
    if first.page != total.page:
        return _is_on_new_page(document, total, lines)
    below = total.top + TOTAL_TO_FOOTER
    # Only the first page is filled up to its end.
    if first.page > 1:
        return is_near(first.top, below)
    count = len(lines)
    if count <= USUAL_COUNT:
        return is_near(first.top, max(below, first.page_height - FOOTER_PLACE))
    last = first.page_height - LAST_LINE_PLACE
    # Measured at the last line, because each distance is rounded.
    if last - LINE * (count - 1) > below:
        return is_near(lines[-1].top, last)
    return is_near(first.top, below)


def _is_on_new_page(document: Document, total: Text, lines: Lines) -> bool:
    top, bottom = MARGINS
    for space in SPACES_ABOVE:
        flow = TextFlow.between(document.pages, (top + space, bottom))
        if is_near(lines[0].top, top + space):
            return flow.can_start(total, lines, TOTAL_TO_FOOTER)
    return False


def _take_block(column: Text, top: float) -> Lines:
    """Returns the lines of a column, which starts as high as the others and has no gaps, or none."""
    lines = column.lines
    is_clear = bool(lines) and is_near(column.top, top)
    return lines if is_clear and is_block(lines, LINE) else ()
