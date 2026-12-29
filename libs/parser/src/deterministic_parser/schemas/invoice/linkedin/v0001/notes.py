"""Reads the notes, which have the last page for themselves."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.invoice.linkedin.v0001.frame import (
    SAME_HEIGHT,
    SMALL_SIZE,
    is_below,
    is_near,
    is_text,
    split_paragraphs,
)
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import CLEAR_LABELS, LABELS

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.linkedin.v0001.sheets import Sheet

LEFT = 20.25
LINE = 12
PARAGRAPH = 18
# The notes start at the first of these places, but below a long title.
TOP = 80.4
BELOW_TITLE = 29.25


def read_notes(document: Document, sheet: Sheet) -> None:
    """Returns each paragraph as a text of its own. Their wording is free, so only their form tells them.

    All of them stay leftovers if one line does not fit, or has a label of the layout.
    """
    lines = sheet.body.lines
    top = max(TOP, sheet.title[-1].top + BELOW_TITLE)
    if not lines or not is_near(lines[0].top, top, SAME_HEIGHT):
        return
    paragraphs = split_paragraphs(lines, LINE)
    for before, after in pairwise(paragraphs):
        if not is_below(before[-1], after[0], PARAGRAPH):
            return
    if not all(map(_is_note, lines)):
        return
    for paragraph in paragraphs:
        document.variable_text("note", *paragraph)
    warn_about_labels(document, lines)


def _is_note(line: Text) -> bool:
    return is_text(line, LEFT, SMALL_SIZE) and not _has_label(line)


def _has_label(line: Text) -> bool:
    """Tells whether a line has a label that only this layout prints so, or starts with any label and no word after it.

    A note can start with "Total prices" and have the words "invoice number".
    """
    if any(map(line.find_words, CLEAR_LABELS)):
        return True
    return any(_starts_with(line, label) for label in LABELS)


def _starts_with(line: Text, label: Label) -> bool:
    found = line.find_words(label, any_case=True)
    if found is None or found.left != line.left:
        return False
    rest = line.leave_out(found)
    return not rest or not rest.text[0].isalpha()
