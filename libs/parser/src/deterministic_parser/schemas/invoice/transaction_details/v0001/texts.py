"""Reads the texts that somebody has typed: the address, the note, the memo and the names."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.transaction_details.v0001 import labels

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Lines

# Such as "Fax: 23", but not "10:30", "c/o: Sam" or "https://shop.example".
UNKNOWN_LABEL = r"(?<![0-9])(?<![cC]/[oO]):(?=\s|$)"
# A usual word is a label if nothing or no other word follows, as in "Date" and "Date: 5", but not in "Date Palm Ltd".
NO_WORD = re.compile(r"[\W_]*(?:[0-9].*)?")


def has_label(line: Text) -> bool:
    """Tells whether a line has a known label of the layout, so that it may not be a part of the text."""
    if any(line.find_words(label, any_case=True) for label in labels.CLEAR_LABELS):
        return True
    starts = [line.find_words(label, any_case=True) for label in labels.USUAL_LABELS]
    return any(_is_label(line, start) for start in starts if start)


def read_block(document: Document, name: str, lines: Lines) -> bool:
    """Reads a text, or leaves all of it if a line has a known label. An unknown label only causes a warning."""
    if not lines or any(map(has_label, lines)):
        return False
    document.data.read(name, *lines)
    for line in lines:
        if line.search(UNKNOWN_LABEL):
            message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
            document.warn("labelled_line_in_text", message, line)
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
