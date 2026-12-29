"""Reads the receiver of the payment, and the box with the help below it."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import (
    ABOVE_HEADING,
    BELOW_HEADING,
    SMALL_SIZE,
)
from deterministic_parser.schemas.invoice.transaction_details.v0001.texts import has_label, read_block

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Frame, Lines, Range
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Section, Sheet

# All lengths are in points at the usual scale, from the top of one line to that of the next one.
TO_STATUS = (9.5, 12.8)
TO_HELP = (19.3, 23)
BELOW_HELP = (22, 27.5)
HELP_INDENT = 8.5
FIRST_HELP_LINE = (11.2, 14.5)
# The box with the help ends before the right edge of the page.
HELP_MARGIN = 18
# The label and the name.
LEAST_LINES = 2
# What the seller tells below its name: a web address, an email address or a number. Only a number can have a space.
ADDRESS = re.compile(r"(?=.*[^\W\d_])\S+[.@/]\S+")
NUMBER = re.compile(r"[+]?(?=(?:\D*[0-9]){7})[0-9 ()./-]+")
VERIFIED = re.compile("(?:[A-Z][A-Za-z-]* - )?(?:Unverified|Verified)")


class _Next(NamedTuple):
    """The part below another one, and how far it is away."""

    line: Text | None
    distances: Range


def find_receiver(section: Section | None) -> str:
    """Returns the name of the receiver before it is read, because the label of the note has it too."""
    lines = section.lines if section else ()
    # The first line is the label.
    names = [line.text for line in lines[1:2]]
    return "".join(names)


def read_customer(sheet: Sheet, section: Section) -> None:
    """Reads the parts from the end, because each one has to know what stands below it."""
    frame = sheet.frame
    start = _find_help(frame, section.lines)
    lines = list(section.lines[:start])
    help_lines = section.lines[start:]
    below = _Next(section.below, ABOVE_HEADING)
    if help_lines:
        _read_help(sheet, help_lines, section.below)
        below = _Next(help_lines[0], TO_HELP)
    if lines and lines[-1].find_words(labels.RECEIVER_STATUS):
        status = lines.pop()
        _read_status(sheet, status, below)
        below = _Next(status, TO_STATUS)
    if _is_receiver(frame, section.heading, lines, below):
        _read_receiver(sheet, section.heading, lines)


def _find_help(frame: Frame, lines: Lines) -> int:
    """Returns the number of the first line that starts where the box has its label, or of the end."""
    indent = frame.left + HELP_INDENT * frame.unit
    for number, line in enumerate(lines):
        if frame.is_near(line.left, indent):
            return number
    return len(lines)


def _read_help(sheet: Sheet, lines: Lines, below: Text | None) -> None:
    """Reads the text in the box, whose lines start behind the label."""
    first, *others = lines
    label = first.find_words(labels.HELP)
    if label is None or not sheet.frame.is_text(first, SMALL_SIZE):
        return
    texts = [first.leave_out(label), *others]
    if not all(texts) or texts[0].left < label.right:
        return
    is_closed = sheet.frame.precedes(lines[-1], below, BELOW_HELP)
    if is_closed and _is_help(sheet.frame, texts):
        sheet.document.label(label, labels.HELP)
        sheet.document.variable_text("help", *texts)


def _is_help(frame: Frame, texts: Lines) -> bool:
    """Tells whether the texts behind the label are one, which fills the width of the box."""
    left = texts[0].left
    width = (frame.right - left) / frame.unit - HELP_MARGIN
    are_lines = frame.are_texts(texts, SMALL_SIZE, left)
    if not are_lines or any(map(has_label, texts)):
        return False
    first, *others = texts
    are_near = frame.are_connected(others)
    if others:
        are_near = are_near and frame.follows(first, others[0], FIRST_HELP_LINE)
    return are_near and blocks.are_full(frame, texts, width)


def _read_status(sheet: Sheet, line: Text, below: _Next) -> None:
    """Reads what the payment provider says about the receiver."""
    found = sheet.document.split_label(line, labels.RECEIVER_STATUS)
    is_line = sheet.frame.is_line(line, SMALL_SIZE)
    if found is None or not found.rest or not is_line:
        return
    is_closed = sheet.frame.precedes(line, *below)
    if is_closed and VERIFIED.fullmatch(found.rest.text):
        sheet.document.label(found.wording, labels.RECEIVER_STATUS)
        sheet.document.data.read("receiver_status", found.rest)


def _is_receiver(frame: Frame, heading: Text, lines: Lines, below: _Next) -> bool:
    """Tells whether a label, a name and maybe some contacts fill the space between two parts."""
    if len(lines) < LEAST_LINES or not blocks.is_block(frame, lines):
        return False
    is_near = frame.precedes(heading, lines[0], BELOW_HEADING)
    contacts = pairwise(lines[1:])
    are_contacts = all(_is_contact(frame, *pair) for pair in contacts)
    return is_near and are_contacts and frame.precedes(lines[-1], *below)


def _is_contact(frame: Frame, before: Text, line: Text) -> bool:
    """Tells whether a line below the name is a whole address or number, or the rest of a long address."""
    if ADDRESS.fullmatch(line.text) or NUMBER.fullmatch(line.text):
        return True
    has_space = " " in f"{before.text}{line.text}"
    return not has_space and blocks.is_broken(frame, before, line, frame.width)


def _read_receiver(sheet: Sheet, heading: Text, lines: Lines) -> None:
    label, name, *contacts = lines
    if not labels.CONTACT.is_known(label.text):
        return
    if read_block(sheet.document, "receiver", [name]):
        sheet.document.label(heading, labels.CUSTOMER)
        sheet.document.label(label, labels.CONTACT)
        sheet.document.data.read("receiver_contact", *contacts)
