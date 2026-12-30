"""Reads the comment below the items."""

from math import inf
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import has_label_with_colon, warn_about_labels_in_sentences
from deterministic_parser.schemas.invoice.billzone.v0001.labels import LABELS, SENTENCE_LABELS, STATUS, TOTAL

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.places import Lines
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader

WORD_BEHIND = r"^[\W_]*[^\W\d_]"


def read_comment(reader: Reader, lines: Lines) -> None:
    """Reads the comment, or leaves all of it if one of its lines has a label of the layout.

    There is no warning for a line such as "Period: 17", because every original has one.
    """
    if not any(map(_has_label, lines)):
        reader.document.data.read("comment", *lines)
        warn_about_labels_in_sentences(reader.document, lines, SENTENCE_LABELS)
        STATUS.warn_about_sentences(reader.document, lines)


def _has_label(line: Text) -> bool:
    """Tells whether a line has a label. A usual word such as "Amount" is one only if no word follows it."""
    is_total = any(line.find_words(label, any_case=True) for label in TOTAL)
    if is_total or has_label_with_colon([line], SENTENCE_LABELS):
        return True
    return any(_starts_with(line, label.wordings[0]) for label in LABELS)


def _starts_with(line: Text, wording: str) -> bool:
    found = line.find_words(wording, any_case=True)
    if found is None:
        return False
    rest = line.leave_out(found)
    if found.indexes[0] > min(rest.indexes, default=inf):
        return False
    return not rest or rest.search(WORD_BEHIND) is None
