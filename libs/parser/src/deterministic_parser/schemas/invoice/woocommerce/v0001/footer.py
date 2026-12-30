"""Reads the text at the end, which can have any wording, so only its place tells it from a stray text."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import Usual, read_free_text
from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import LINE, is_rounded
from deterministic_parser.schemas.invoice.woocommerce.v0001.labels import CLEAR_LABELS
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame, Lines

# The shop writes the text, so a sentence can have the words of these labels. None of them is an amount.
USUAL = Usual(in_sentences=CLEAR_LABELS)
MARGINS = (28, 17)
MIDDLE = 237.5
MIDDLE_TOLERANCE = 1.2
TOTAL_TO_FOOTER = 38.25
# From the top of the first line, and from the top of the last one, to the end of the paper.
FOOTER_PLACE = 80.75
LAST_LINE_PLACE = 28.3
PAGE_START = 38.7


def read_footer(document: Document, frame: Frame, total: Text, lines: Lines) -> None:
    """Reads the lines below the total, if they are a block in the middle and stand where the layout has them."""
    are_in_the_middle = [_is_in_the_middle(frame, line) for line in lines]
    if not lines or not all(are_in_the_middle):
        return
    if frame.are_lines(lines) and _is_in_its_place(document, frame, total, lines):
        read_free_text(document, "footer", lines, clear=(), usual=USUAL)


def _is_in_the_middle(frame: Frame, line: Text) -> bool:
    middle = (line.left + line.right) / 2
    is_text = frame.is_text(line, line.left)
    return is_text and frame.is_near(middle, frame.place(MIDDLE), MIDDLE_TOLERANCE)


def _is_in_its_place(document: Document, frame: Frame, total: Text, lines: Lines) -> bool:
    first = lines[0]
    if first.page != total.page:
        flow = TextFlow.between(document.pages, MARGINS)
        is_at_the_start = frame.starts_page(first, PAGE_START)
        return is_at_the_start and flow.can_start(total, lines, TOTAL_TO_FOOTER * frame.unit)
    place = total.top / frame.unit + TOTAL_TO_FOOTER
    # Only on the first page, the text is at the end of the paper.
    if first.page == 1:
        height = first.page_height / frame.unit
        length = LINE * (len(lines) - 1)
        place = max(place, height - max(FOOTER_PLACE, LAST_LINE_PLACE + length))
    return is_rounded(first.top / frame.unit - place)
