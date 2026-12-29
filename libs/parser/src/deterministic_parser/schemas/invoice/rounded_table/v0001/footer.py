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
PAGE_START = 57.1


def read_footer(document: Document, total: Text, rest: Lines) -> None:
    """Reads the lines below the total, if they stand where the layout has them."""
    if not rest or not _is_in_its_place(document, total, rest):
        return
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
    if end_at(lines, RIGHT) and not any(found):
        document.data.read("seller_details", *lines)


def _is_in_its_place(document: Document, total: Text, lines: Lines) -> bool:
    """Tells whether the first line is at the end of the first page, right below the totals, or at the top of a page."""
    first = lines[0]
    if first.page != total.page:
        flow = TextFlow.between(document.pages, MARGINS)
        return is_near(first.top, PAGE_START) and flow.can_start(total, lines, TOTAL_TO_FOOTER)
    below = total.top + TOTAL_TO_FOOTER
    # Only the first page is filled up to its end.
    end = first.page_height - FOOTER_PLACE if first.page == 1 else below
    return is_near(first.top, max(below, end))


def _take_block(column: Text, top: float) -> Lines:
    """Returns the lines of a column, which starts as high as the others and has no gaps, or none."""
    lines = column.lines
    is_clear = bool(lines) and is_near(column.top, top)
    return lines if is_clear and is_block(lines, LINE) else ()
