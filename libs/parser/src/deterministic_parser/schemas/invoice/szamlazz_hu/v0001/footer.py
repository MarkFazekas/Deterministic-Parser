"""Finds and reads what stands at the bottom of every page.

These are the contacts of the seller, a note of the billing service, and the number of the page. The older state of the
design has the note at the right, below the name of the service and its slogan.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    FOOTER,
    LEFT,
    TINY,
    TITLE,
    has_size,
    is_near,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import CLEAR_LABELS, PAGE, STATUS

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader

NUMBER_MIDDLE = 302.6
MIDDLE_TOLERANCE = 1.5
NUMBER = "[0-9]+/[0-9]+$"
# From the top of one line to the top of the next. It is larger on the first of several pages.
LINE = 10.2
CONTACTS_TO_NOTE = 22.7
FOOTER_DISTANCE = 1.8
# The columns end before these edges.
CONTACTS_RIGHT = 280
BRAND_LEFT = 431.1
BRAND_START = 420
BRAND_HEIGHT = 32
BRAND_SIZES = (TITLE, TINY, TINY)


class Page(NamedTuple):
    """The parts of a page."""

    body: Text
    contacts: Lines
    # Of the billing service.
    note: Lines
    number: Text
    # The top of the footer.
    end: float


def split_pages(pages: Sequence[Text]) -> list[Page]:
    """Splits every page at its footer."""
    return [_split_page(page) for page in pages]


def read_notes(reader: Reader, pages: Sequence[Page]) -> None:
    """Reads the page numbers, if they are right, and the note of the service, which is returned once."""
    first, *others = pages
    digits = [_read_number(reader, page.number, len(pages)) for page in pages]
    reader.document.variable_text("page_numbers", *filter(None, digits))
    if not any(map(_has_label, first.note)):
        reader.document.variable_text("service_note", *first.note)
        STATUS.warn_about_prose(reader.document, first.note)
    for other in others:
        reader.repeat(first.note, other.note)


def _read_number(reader: Reader, number: Text, pages: int) -> Text | None:
    """Claims the word before a page number, and returns the digits if they are right."""
    digits = number.search(NUMBER)
    expected = f"{number.page}/{pages}"
    if digits is None or digits.text != expected:
        return None
    return digits if reader.claim(number.leave_out(digits), PAGE) else None


def _has_label(line: Text) -> bool:
    return any(line.find_words(label) for label in CLEAR_LABELS)


def _split_page(page: Text) -> Page:
    number = _find_number(page)
    if number is None:
        message = f"The number of page {page.page} is missing"
        raise SchemaError(message)
    left = page.within(right=CONTACTS_RIGHT, bottom=number.bottom)
    lines = list(filter(_is_contact, reversed(left.lines)))
    lowest = _take_group(lines, number, 0)
    note = _find_brand(page, number)
    contacts = lowest
    if not note:
        note = lowest
        above_note = lowest[0] if lowest else number
        contacts = _take_group(lines[len(lowest) :], above_note, CONTACTS_TO_NOTE)
    footer = (*contacts, *note, number)
    end = min(line.top for line in footer)
    return Page(page.within(bottom=end), contacts, note, number, end)


def _find_number(page: Text) -> Text | None:
    found = list(filter(_is_number, page.cells))
    return found[-1] if found else None


def _is_contact(line: Text) -> bool:
    return has_size(line, FOOTER) and starts_at(line, LEFT)


def _is_number(cell: Text) -> bool:
    if not is_text(cell, FOOTER) or cell.search(NUMBER) is None:
        return False
    middle = (cell.left + cell.right) / 2
    return is_near(middle, NUMBER_MIDDLE, MIDDLE_TOLERANCE)


def _take_group(lines: Lines, below: Text, distance: float) -> Lines:
    """Takes the lines that stand at a distance above a text, and those above them, and returns them from the top."""
    group: list[Text] = []
    for line in lines:
        if not is_near(below.top - line.top, distance, FOOTER_DISTANCE):
            break
        group.insert(0, line)
        below = line
        distance = LINE
    return group


def _find_brand(page: Text, number: Text) -> Lines:
    lines = page.within(left=BRAND_START, top=number.top - BRAND_HEIGHT).lines
    if len(lines) != len(BRAND_SIZES):
        return ()
    have_sizes = all(map(has_size, lines, BRAND_SIZES, strict=True))
    are_in_place = all(starts_at(line, BRAND_LEFT) for line in lines)
    return lines if have_sizes and are_in_place else ()
