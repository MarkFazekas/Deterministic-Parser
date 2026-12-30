"""Finds and reads the footer: the number of the page, a legal note and a note of the billing service."""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import (
    is_block,
    is_near,
    is_text_from,
    is_text_to,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

DIGITS = "^[0-9]+/[0-9]+"
# A footer line that stands a little higher than the number belongs to it too.
ROOM = 2


class FooterStyle(NamedTuple):
    """The measures of the footer in one design. A distance is from the top of the number to the top of a note."""

    size: float
    left: float
    service_right: float
    top: float
    top_tolerance: float
    number_to_legal: float
    number_to_service: float
    # How far a note can be from its place.
    note_tolerance: float
    line: float


class Footer(NamedTuple):
    """The parts of a footer."""

    page_number: Text
    legal_note: Lines
    service_note: Lines

    @property
    def top(self) -> float:
        """Where the content of the page ends."""
        return self.page_number.top - ROOM


def find_footer(page: Text, style: FooterStyle) -> Footer | None:
    """Finds the parts by their places."""
    # A long comment can have a line with the same form, and the footer is below it.
    numbers = [cell for cell in page.cells if _is_page_number(cell, style)]
    if not numbers:
        return None
    number = numbers[-1]
    footer = page.within(top=number.top - ROOM)
    notes = [cell for cell in footer.cells if cell != number]
    legal = [cell for cell in notes if is_text_from(cell, style.left, style.size)]
    service = [cell for cell in notes if is_text_to(cell, style.service_right, style.size)]
    return Footer(
        page_number=number,
        legal_note=_take_note(legal, number.top + style.number_to_legal, style),
        service_note=_take_note(service, number.top + style.number_to_service, style),
    )


def read_footers(reader: Reader, footers: Sequence[Footer], label: Label, clear: Iterable[Label]) -> None:
    """Reads the page numbers, if they are right, and the notes, which are returned once.

    A note with one of the clear labels may be another part of the document.
    """
    read_number = partial(_read_page_number, reader, label, len(footers))
    digits = [read_number(footer.page_number) for footer in footers]
    reader.document.variable_text("page_numbers", *filter(None, digits))
    read_note = partial(_read_note, reader, tuple(clear))
    read_note("legal_note", [footer.legal_note for footer in footers])
    read_note("service_note", [footer.service_note for footer in footers])


def _is_page_number(cell: Text, style: FooterStyle) -> bool:
    if not is_near(cell.top, style.top, style.top_tolerance):
        return False
    if not is_text_from(cell, style.left, style.size):
        return False
    return cell.search(DIGITS) is not None


def _take_note(lines: Lines, top: float, style: FooterStyle) -> Lines:
    """Takes the lines of a note, if they start at this height and stand below each other without a gap."""
    if not lines:
        return ()
    if not is_near(lines[0].top, top, style.note_tolerance):
        return ()
    return lines if is_block(lines, style.line) else ()


def _read_note(reader: Reader, clear: Iterable[Label], name: str, notes: Sequence[Lines]) -> None:
    first, *others = notes
    if not any(line.find_words(label) for line in first for label in clear):
        reader.document.variable_text(name, *first)
        reader.status.warn_about_prose(reader.document, first)
    for other in others:
        reader.repeat(first, other)


def _read_page_number(reader: Reader, label: Label, pages: int, number: Text) -> Text | None:
    """Claims the word behind a page number, and returns the digits if they are right."""
    digits = number.search(DIGITS)
    expected = f"{number.page}/{pages}"
    if digits is None or digits.text != expected:
        return None
    return digits if reader.claim(number.leave_out(digits), label) else None
