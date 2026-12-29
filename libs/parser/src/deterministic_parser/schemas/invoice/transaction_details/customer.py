"""Reads the receiver of the payment, and the box with the help below it."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.transaction_details import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.contacts import is_contact
from deterministic_parser.schemas.invoice.transaction_details.texts import has_label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.design import Range
    from deterministic_parser.schemas.invoice.transaction_details.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.transaction_details.parts import Section, Sheet

# All lengths are in points at the usual scale, from the top of one line to that of the next one.
TO_STATUS = (9.5, 12.8)
FIRST_HELP_LINE = (11.2, 14.5)
# The label and the name.
LEAST_LINES = 2
# Such as "Non-US - Verified". Another word in front of it could turn the meaning around.
VERIFIED = re.compile("(?:(?:Non-)?[A-Z]{2} - )?(?:Unverified|Verified)")


class _Next(NamedTuple):
    """The part below another one, and how far it is away."""

    line: Text | None
    distances: Range


def find_receiver(frame: Frame, section: Section | None) -> str:
    """Returns the name of the receiver before it is read, because the label of the note has it too."""
    # The first line is the label.
    lines = section.lines[1:] if section else ()
    count = _count_name_lines(frame, lines)
    return "\n".join(line.text for line in lines[:count])


def read_customer(sheet: Sheet, section: Section) -> None:
    """Reads the parts from the end, because each one has to know what stands below it."""
    frame = sheet.frame
    start = _find_help(frame, section.lines)
    lines = list(section.lines[:start])
    help_lines = section.lines[start:]
    below = _Next(section.below, frame.design.text.end)
    if help_lines:
        _read_help(sheet, help_lines, section.below)
        below = _Next(help_lines[0], frame.design.help_box.above)
    if lines and lines[-1].find_words(labels.RECEIVER_STATUS):
        status = lines.pop()
        _read_status(sheet, status, below)
        below = _Next(status, TO_STATUS)
    if _is_receiver(frame, section.heading, lines, below):
        _read_receiver(sheet, section.heading, lines)


def _find_help(frame: Frame, lines: Lines) -> int:
    """Returns the number of the first line that starts where the box has its label, or of the end."""
    indent = frame.left + frame.design.help_box.indent * frame.unit
    for number, line in enumerate(lines):
        if frame.is_near(line.left, indent):
            return number
    return len(lines)


def _read_help(sheet: Sheet, lines: Lines, below: Text | None) -> None:
    """Reads the text in the box, whose lines start behind the label."""
    first, *others = lines
    frame, form = sheet.frame, sheet.frame.design.help_box
    label = first.find_words(labels.HELP)
    if label is None or not frame.is_text(first, form.size):
        return
    texts = [first.leave_out(label), *others]
    if not all(texts) or texts[0].left < label.right:
        return
    is_closed = frame.precedes(lines[-1], below, form.end)
    if is_closed and _is_help(frame, texts):
        sheet.document.label(label, labels.HELP)
        sheet.document.variable_text("help", *texts)


def _is_help(frame: Frame, texts: Lines) -> bool:
    """Tells whether the texts behind the label are one, which fills the width of the box."""
    left = texts[0].left
    form = frame.design.help_box
    width = (frame.right - left) / frame.unit - form.space
    are_lines = frame.are_texts(texts, form.size, left)
    if not are_lines or any(map(has_label, texts)):
        return False
    first, *others = texts
    are_near = frame.are_connected(others)
    if others:
        are_near = are_near and frame.follows(first, others[0], FIRST_HELP_LINE)
    return are_near and blocks.are_full(frame, texts, width)


def _read_status(sheet: Sheet, line: Text, below: _Next) -> None:
    """Reads what the payment provider says about the receiver."""
    frame = sheet.frame
    found = sheet.document.split_label(line, labels.RECEIVER_STATUS)
    is_line = frame.is_line(line, frame.design.text.size)
    if found is None or not found.rest or not is_line:
        return
    is_closed = frame.precedes(line, *below)
    if is_closed and VERIFIED.fullmatch(found.rest.text):
        sheet.document.label(found.wording, labels.RECEIVER_STATUS)
        sheet.document.data.read("receiver_status", found.rest)


def _count_name_lines(frame: Frame, lines: Lines) -> int:
    """Counts the lines of a name. It takes another one only if the one before is full."""
    for number, (before, line) in enumerate(pairwise(lines), start=1):
        is_full = blocks.is_full(frame, before, line, frame.width)
        if is_contact(line.text) or not is_full:
            return number
    return len(lines)


def _is_receiver(frame: Frame, heading: Text, lines: Lines, below: _Next) -> bool:
    """Tells whether a label, a name and maybe some contacts fill the space between two parts."""
    if len(lines) < LEAST_LINES or not blocks.is_block(frame, lines):
        return False
    is_near = frame.precedes(heading, lines[0], frame.design.text.first)
    # The last line of the name stands at this place, because the label is the first line.
    place = _count_name_lines(frame, lines[1:])
    contacts = pairwise(lines[place:])
    are_contacts = all(_is_contact(frame, *pair) for pair in contacts)
    return is_near and are_contacts and frame.precedes(lines[-1], *below)


def _is_contact(frame: Frame, before: Text, line: Text) -> bool:
    """Tells whether a line below the name is a whole address or number, or the rest of a long address."""
    if is_contact(line.text):
        return True
    has_space = " " in f"{before.text}{line.text}"
    return not has_space and blocks.is_broken(frame, before, line, frame.width)


def _read_receiver(sheet: Sheet, heading: Text, lines: Lines) -> None:
    label, *others = lines
    count = _count_name_lines(sheet.frame, others)
    name, contacts = others[:count], others[count:]
    if not labels.CONTACT.is_known(label.text):
        return
    if read_free_text(sheet.document, "receiver", name, clear=labels.CLEAR_LABELS):
        sheet.document.label(heading, labels.CUSTOMER)
        sheet.document.label(label, labels.CONTACT)
        sheet.document.data.read("receiver_contact", *contacts)
