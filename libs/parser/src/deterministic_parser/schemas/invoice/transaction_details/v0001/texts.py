"""Reads the texts that the buyer has typed, and tells whether a text has a label."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.invoice.transaction_details.v0001 import labels

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Lines

# A usual word is a label if nothing or no other word follows, as in "Date" and "Date: 5", but not in "Date Palm Ltd".
NO_WORD = re.compile(r"[\W_]*(?:[0-9].*)?")


def has_label(line: Text) -> bool:
    """Tells whether a line has a known label of the layout, so that it may not be a part of the text."""
    if any(line.find_words(label, any_case=True) for label in labels.CLEAR_LABELS):
        return True
    starts = [line.find_words(label, any_case=True) for label in labels.USUAL_LABELS]
    return any(_is_label(line, start) for start in starts if start)


def read_typed_text(document: Document, name: str, lines: Lines) -> bool:
    """Reads a note or a memo, or leaves all of it if a line has a known label.

    Buyers often start one with "Invoice 17" or "Item 7". So the words that are only the title of the page or the header
    of a column are no labels here, as they are for `read_free_text`.
    """
    if not lines or any(map(has_label, lines)):
        return False
    document.data.read(name, *lines)
    warn_about_labels(document, lines)
    return True


def join(lines: Lines) -> str:
    """Joins some lines without the gaps, so that texts with other line breaks can be compared."""
    return squash("".join(line.text for line in lines))


def squash(text: str) -> str:
    """Leaves out the gaps and the line breaks."""
    return "".join(text.split())


def _is_label(line: Text, start: Text) -> bool:
    if start.indexes[0] != line.indexes[0]:
        return False
    rest = line.leave_out(start)
    return NO_WORD.fullmatch(rest.text) is not None
