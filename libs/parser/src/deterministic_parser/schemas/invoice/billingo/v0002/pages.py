"""Splits every page into what it repeats and its content.

At the top are the title and the number of the document, and at the bottom the number of the page, a legal note and a
note of the billing service.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.billingo.geometry import (
    SAME_DISTANCE,
    follows,
    is_block,
    is_near,
    is_text_from,
    is_text_to,
)
from deterministic_parser.schemas.invoice.billingo.v0002.check import find_design
from deterministic_parser.schemas.invoice.billingo.v0002.frame import LEFT, TINY, TITLE_LEFT, Design
from deterministic_parser.schemas.invoice.billingo.v0002.labels import CLEAR_LABELS, PAGE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

TITLE_TO_NUMBER = 20.8
FOOTER_TOP = 780.9
FOOTER_TOLERANCE = 1.5
FOOTER_LINE = 8.4
NUMBER_TO_LEGAL = 7.9
# The note of the service starts a little lower than the page number.
NUMBER_TO_SERVICE = 3.9
SERVICE_RIGHT = 469.5
DIGITS = "^[0-9]+/[0-9]+"
# A footer line that stands a little higher than the number belongs to it too.
FOOTER_ROOM = 2


class Page(NamedTuple):
    """The parts of a page."""

    design: Design
    title: Text
    # Those of the number of the document, which can be long.
    number: Lines
    # What stands between the number and the footer.
    body: Text
    page_number: Text
    legal_note: Lines
    service_note: Lines

    @property
    def head(self) -> Lines:
        """What every page repeats at its top."""
        return (self.title, *self.number)


def split_page(page: Text) -> Page:
    """Finds the parts of a page by their places."""
    page_number = _find_page_number(page)
    title = next(filter(find_design, page.lines), None)
    design = find_design(title) if title else None
    if page_number is None or title is None or design is None:
        message = f"The title or the number of page {page.page} is missing"
        raise SchemaError(message)
    footer = page.within(top=page_number.top - FOOTER_ROOM).cells
    notes = [cell for cell in footer if cell != page_number]
    number = _find_number(page, title, design)
    end = page_number.top - FOOTER_ROOM
    head = (title, *number)
    return Page(
        design=design,
        title=title,
        number=number,
        body=page.within(top=head[-1].bottom, bottom=end),
        page_number=page_number,
        legal_note=_take_note(
            [cell for cell in notes if is_text_from(cell, LEFT, TINY)],
            page_number.top + NUMBER_TO_LEGAL,
        ),
        service_note=_take_note(
            [cell for cell in notes if is_text_to(cell, SERVICE_RIGHT, TINY)],
            page_number.top + NUMBER_TO_SERVICE,
        ),
    )


def read_footers(reader: Reader, pages: Sequence[Page]) -> None:
    """Reads the page numbers, if they are right, and the notes, which are returned once."""
    digits = [_read_page_number(reader, page.page_number, len(pages)) for page in pages]
    reader.document.variable_text("page_numbers", *filter(None, digits))
    first, *others = pages
    for name in ("legal_note", "service_note"):
        lines = getattr(first, name)
        if not any(map(_has_label, lines)):
            reader.document.variable_text(name, *lines)
        for other in others:
            reader.repeat(lines, getattr(other, name))


def _find_page_number(page: Text) -> Text | None:
    # A long comment can have a line with the same form, and the footer is below it.
    found = list(filter(_is_page_number, page.cells))
    return found[-1] if found else None


def _is_page_number(cell: Text) -> bool:
    if not is_near(cell.top, FOOTER_TOP, FOOTER_TOLERANCE):
        return False
    return is_text_from(cell, LEFT, TINY) and cell.search(DIGITS) is not None


def _find_number(page: Text, title: Text, design: Design) -> Lines:
    lines: list[Text] = []
    above, distance = title, TITLE_TO_NUMBER
    for line in page.within(top=title.bottom).lines:
        is_in_place = is_text_from(line, TITLE_LEFT, design.title_size)
        if not is_in_place or not follows(above, line, distance):
            break
        lines.append(line)
        above, distance = line, design.number_line
    return lines


def _take_note(lines: Lines, top: float) -> Lines:
    """Takes the lines of a note, if they start at this height and stand below each other without a gap."""
    if not lines or not is_near(lines[0].top, top, SAME_DISTANCE):
        return ()
    return lines if is_block(lines, FOOTER_LINE) else ()


def _read_page_number(reader: Reader, number: Text, pages: int) -> Text | None:
    """Claims the word behind a page number, and returns the digits if they are right."""
    digits = number.search(DIGITS)
    expected = f"{number.page}/{pages}"
    if digits is None or digits.text != expected:
        return None
    return digits if reader.claim(number.leave_out(digits), PAGE) else None


def _has_label(line: Text) -> bool:
    return any(line.find_words(label) for label in CLEAR_LABELS)
