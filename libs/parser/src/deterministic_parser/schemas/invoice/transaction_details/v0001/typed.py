"""Reads the texts that the buyer has typed: the note to the seller and the memo."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.invoice.transaction_details import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.fields import order_fields
from deterministic_parser.schemas.invoice.transaction_details.grid import are_at_place
from deterministic_parser.schemas.invoice.transaction_details.texts import has_label, join, squash

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.transaction_details.frame import Lines
    from deterministic_parser.schemas.invoice.transaction_details.grid import Field
    from deterministic_parser.schemas.invoice.transaction_details.parts import Section, Sheet


def read_note(sheet: Sheet, fields: Sequence[Field], names: Sequence[str]) -> str:
    """Reads and returns the note to the seller, who has these names, if the page has one."""
    ordered = order_fields(sheet.frame, fields)
    notes = [field for field, role in ordered if role == labels.NOTE]
    return _read_note(sheet, notes[0], names) if notes else ""


def read_memo(sheet: Sheet, section: Section) -> None:
    """Reads the memo, which is the end of the page."""
    is_whole = blocks.is_between(sheet.frame, section)
    if is_whole and _read_typed_text(sheet.document, "memo", section.lines):
        sheet.document.label(section.heading, labels.MEMO)


def _read_note(sheet: Sheet, field: Field, names: Sequence[str]) -> str:
    """Reads the note to the seller, whose label ends with the name of the seller and can take several lines."""
    document, frame = sheet.document, sheet.frame
    label = field.wording.find_words(labels.NOTE)
    is_at_place = are_at_place(frame, field, frame.design.fields.usual)
    if label is None or not is_at_place:
        return ""
    printed = [field.wording.leave_out(label), *field.lines]
    end = _find_end(printed, set(map(squash, names)))
    note = printed[end:]
    if not _read_typed_text(document, "note", note):
        return ""
    document.label(label, labels.NOTE)
    for line in printed[:end]:
        document.fixed_text(line, line.text)
    return join(note)


def _find_end(lines: Lines, names: set[str]) -> int:
    """Counts the lines of the name in the label. The page does not show where it ends, so it has to be a known one."""
    name = ""
    for count, line in enumerate(lines, start=1):
        name += squash(line.text)
        if name in names:
            return count
    return len(lines)


def _read_typed_text(document: Document, name: str, lines: Lines) -> bool:
    """Reads a note or a memo, or leaves all of it if a line has a known label.

    Buyers often start one with "Invoice 17" or "Item 7". So the words that are only the title of the page or the header
    of a column are no labels here, as they are for `read_free_text`.
    """
    if not lines or any(map(has_label, lines)):
        return False
    document.data.read(name, *lines)
    warn_about_labels(document, lines)
    return True
