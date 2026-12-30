"""Reads the comment below the totals, and the slanted stamp below it."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.comment import (
    NO_COMMENT,
    Comment,
    CommentLabels,
    CommentStyle,
    claim_comment,
    collect_comment,
    find_label,
    read_stamp,
    read_text,
)
from deterministic_parser.schemas.invoice.billingo.geometry import follows, is_text_from
from deterministic_parser.schemas.invoice.billingo.references import ReferenceStyle, read_reference
from deterministic_parser.schemas.invoice.billingo.v0002 import labels
from deterministic_parser.schemas.invoice.billingo.v0002.frame import LEFT, SMALL
from deterministic_parser.schemas.invoice.billingo.v0002.title import DOCUMENT_NUMBER

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0002.table import Table

TOTALS_TO_LABEL = 26.5
# If the currency of the total is on a line of its own.
CURRENCY_TO_LABEL = 44
LABEL_TO_TEXT = 11.2
# With an empty line between two paragraphs or without.
LINES = (10.8, 21.6)
TEXT_TO_STAMP = 25
LABEL_TO_STAMP = TEXT_TO_STAMP
STAMP_TOLERANCE = 1.4
STYLE = CommentStyle(SMALL, LABEL_TO_TEXT, LINES, TEXT_TO_STAMP, LABEL_TO_STAMP, STAMP_TOLERANCE)
WIDTH = 518
REFERENCE = ReferenceStyle(SMALL, DOCUMENT_NUMBER, WIDTH)
COMMENT_LABELS = CommentLabels(labels.LABELS, labels.OTHER_LABELS, labels.CLEAR_IN_COMMENT)


def find_comment(table: Table) -> Comment:
    """Finds the label with what stands below it. No known document has a comment that starts on another page."""
    label = find_label(table.rest)
    distance = CURRENCY_TO_LABEL if table.currency else TOTALS_TO_LABEL
    if label is None or not is_text_from(label, LEFT, SMALL):
        return NO_COMMENT
    if not follows(table.last, label, distance):
        return NO_COMMENT
    return collect_comment(table.rest, STYLE)


def read_comment(reader: Reader, comment: Comment) -> None:
    """Reads the comment without the reference to another document, which has a field of its own."""
    if claim_comment(reader, comment, labels.COMMENT):
        lines = read_reference(reader, comment.lines, (labels.REFERENCE,), REFERENCE)
        read_text(reader, lines, COMMENT_LABELS)
        read_stamp(reader, comment.stamp, labels.PAID)
