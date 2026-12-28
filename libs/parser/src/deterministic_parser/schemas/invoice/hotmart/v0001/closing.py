"""Reads the small print below the totals: the note to the tax, and the address of the help center."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.frame import (
    CONTENT_END,
    LINK_SIZE,
    SMALL,
    SMALL_START,
    is_single,
)
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import HELP, has_label, starts_with

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance, Frame
    from deterministic_parser.schemas.invoice.hotmart.v0001.labels import Language

TOTAL_TO_NOTE: Distance = (41.5, 44.8)
SMALL_LINE: Distance = (15.8, 18.2)
NOTE_TO_HELP: Distance = (20.8, 23.5)
WIDTH = CONTENT_END - SMALL_START - 1
ASTERISK = r"^\*"
WEB_ADDRESS = re.compile(r"[^\s@]+[.][^\s@]+")
BEFORE_LAST_WORD = r"^\S[\s\S]*(?=\s\S+$)"


class Closing(NamedTuple):
    """The lines of the two paragraphs, of which each can be missing."""

    note: Sequence[Text]
    question: Sequence[Text]

    @property
    def help_label(self) -> Text | None:
        """The sentence before the address of the help center."""
        if not self.question:
            return None
        first = self.question[0]
        if starts_with(first, HELP):
            return first.find_words(HELP)
        return first.search(BEFORE_LAST_WORD)


def find_closing(frame: Frame, above: Text, lines: Sequence[Text]) -> Closing:
    """Finds the two paragraphs. Only the note starts with an asterisk."""
    note = _find_paragraph(frame, above, lines, TOTAL_TO_NOTE)
    if not note or not note[0].search(ASTERISK):
        return Closing((), note)
    others = lines[len(note) :]
    return Closing(note, _find_paragraph(frame, note[-1], others, NOTE_TO_HELP))


def read_note(document: Document, note: Sequence[Text], asterisk: Text | None) -> None:
    """Reads the note, if the asterisk at the tax refers to it."""
    mark = note[0].search(ASTERISK) if note else None
    if mark is None or asterisk is None:
        return
    lines = _cut(note, mark)
    has_other = any(map(has_label, lines))
    if lines and not has_other and all(map(is_single, note)):
        document.fixed_text(mark, "*")
        document.fixed_text(asterisk, "*")
        document.data.read("tax_note", *lines)


def read_help(document: Document, frame: Frame, closing: Closing, language: Language) -> None:
    """Reads the address of the help center. The sentence before it is a label."""
    label = closing.help_label
    if label is None or not frame.is_text(label, SMALL, SMALL_START):
        return
    lines = _cut(closing.question, label)
    if _is_address(frame, lines) and language.claim(document, label, HELP):
        document.data.read("help_center", *lines)


def _find_paragraph(frame: Frame, above: Text, lines: Sequence[Text], distance: Distance) -> list[Text]:
    """Finds the line at this distance, and the lines that continue it because it had no space for them."""
    if not lines or not _starts_below(frame, above, lines[0], distance):
        return []
    count = 1
    for before, line in pairwise(lines):
        is_next = _starts_below(frame, before, line, SMALL_LINE)
        if not is_next or not frame.is_wrapped(before, line, WIDTH):
            break
        count += 1
    return list(lines[:count])


def _starts_below(frame: Frame, above: Text, line: Text, distance: Distance) -> bool:
    is_aligned = frame.is_at(line.left, SMALL_START)
    return is_aligned and frame.follows(above, line, distance)


def _cut(lines: Sequence[Text], start: Text) -> list[Text]:
    """Returns the lines without the start of the first one."""
    first, *others = lines
    parts = (first.within(left=start.right), *others)
    return list(filter(None, parts))


def _is_address(frame: Frame, lines: Sequence[Text]) -> bool:
    """Tells whether the lines are a web address, whose size can be a little smaller than the other small print."""
    address = "".join(line.text for line in lines)
    are_links = [_is_link(frame, line) for line in lines]
    return all(are_links) and WEB_ADDRESS.fullmatch(address) is not None


def _is_link(frame: Frame, line: Text) -> bool:
    has_size = frame.has_size(line, LINK_SIZE) or frame.has_size(line, SMALL)
    return has_size and is_single(line)
