"""Reads what is below the totals, and the numbers of the pages."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import SUPPORT
from deterministic_parser.schemas.invoice.thrivecart.v0001.page_breaks import Part, is_moved
from deterministic_parser.schemas.invoice.thrivecart.v0001.rows import NOTE_SIZE
from deterministic_parser.schemas.invoice.thrivecart.v0001.totals import SIZE

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines

LINK = "Click here to manage your billing details and view purchase history"
# This names the platform. The rest can change, such as the year.
NOTICE = "Your order was processed by ThriveCart."
CONTACT = re.compile(r"https?://\S+|[^\s@:]+@[^\s@:]+[.][^\s@:.]+")
WIDTH = 478.5
# From the top of one line to the top of the next. On a page with much space, the closing part moves down.
SMALLEST_DISTANCE = 36.1
USUAL_DISTANCE = 36.7
SUPPORT_LINE = 10.5
SUPPORT_TO_LINK = (16.4, 17.1)
LINK_TO_NOTICE = (27.6, 28.5)
# All of it stays together. The last line is the notice.
PLACE = 29.5
END = 36.7
PART = Part(first=PLACE, last=END)
PAGE_NUMBER_SIZE = 8
# From the top of the number of the page to the end of the paper.
PAGE_NUMBER_PLACE = 26.8


def read_closing(document: Document, frame: Frame, last_total: Text, lines: Lines) -> None:
    """Reads the contact of the seller, a link without data, and the notice of the platform."""
    texts = [line.text for line in lines]
    if LINK not in texts:
        return
    place = texts.index(LINK)
    block = lines[: place + 2]
    if not _is_below(frame, last_total, block):
        return
    support = lines[:place]
    link, *others = lines[place:]
    if not _is_in_the_middle(frame, link, NOTE_SIZE):
        return
    document.fixed_text(link, LINK)
    if support and frame.follows(support[-1], link, *SUPPORT_TO_LINK):
        _read_support(document, frame, support)
    if others and frame.follows(link, others[0], *LINK_TO_NOTICE):
        _read_notice(document, frame, others[0])


def claim_page_numbers(document: Document, frame: Frame) -> Lines:
    """Claims the last line of each page, and returns nothing if one is not the right number or stands alone."""
    count = len(document.pages)
    pages = filter(_has_content, document.pages)
    numbers = [page.lines[-1] for page in pages]
    are_right = [_is_page_number(frame, number, count) for number in numbers]
    if len(numbers) != count or not all(are_right):
        return ()
    document.variable_text("page_numbers", *numbers)
    return numbers


def _has_content(page: Text) -> bool:
    return len(page.lines) > 1


def _is_page_number(frame: Frame, number: Text, count: int) -> bool:
    if number.text != f"Page {number.page} of {count}":
        return False
    place = number.page_height - PAGE_NUMBER_PLACE * frame.unit
    is_at_the_end = frame.is_near(number.top, place)
    return is_at_the_end and _is_in_the_middle(frame, number, PAGE_NUMBER_SIZE)


def _is_below(frame: Frame, last_total: Text, lines: Lines) -> bool:
    """Tells whether the closing part stands below the totals or at the top of the next page."""
    first = lines[0]
    if first.page == last_total.page:
        return frame.measure(last_total, first) >= SMALLEST_DISTANCE
    return is_moved(frame, last_total, lines, USUAL_DISTANCE, PART)


def _is_in_the_middle(frame: Frame, line: Text, size: float) -> bool:
    return frame.is_text(line, size) and frame.is_centered(line)


def _read_support(document: Document, frame: Frame, lines: Lines) -> None:
    label, *others = lines
    are_clear = all(_is_in_the_middle(frame, line, SIZE) for line in lines)
    found = document.split_label(label, SUPPORT)
    if found is None or not are_clear:
        return
    if others and not _is_long(frame, lines):
        return
    if document.data.read("support_contact", found.rest, *others, convert=_parse_contact):
        document.label(found.wording, SUPPORT)


def _is_long(frame: Frame, lines: Lines) -> bool:
    """Tells whether an address had to move below its label, and is broken only where its line ends."""
    label, *others = lines
    if not SUPPORT.is_known(label.text):
        return False
    if not frame.is_block(lines, SIZE, SUPPORT_LINE):
        return False
    is_moved = frame.is_wrapped(label, others[0], WIDTH)
    return is_moved and frame.are_broken(others, WIDTH)


def _parse_contact(text: str) -> str | None:
    return text if CONTACT.fullmatch(text.replace("\n", "")) else None


def _read_notice(document: Document, frame: Frame, line: Text) -> None:
    is_known = line.text.startswith(NOTICE)
    if is_known and _is_in_the_middle(frame, line, NOTE_SIZE):
        document.variable_text("notice", line)
