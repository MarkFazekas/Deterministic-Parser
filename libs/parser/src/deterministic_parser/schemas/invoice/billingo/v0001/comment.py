"""Reads the comment below the totals, which can go on on the next pages, and the slanted stamp below it."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.comment import (
    NO_COMMENT,
    Comment,
    CommentLabels,
    CommentStyle,
    claim_comment,
    collect_comment,
    find_label,
    is_next,
    read_stamp,
    read_text,
)
from deterministic_parser.schemas.invoice.billingo.geometry import is_text_from
from deterministic_parser.schemas.invoice.billingo.references import ReferenceStyle, read_reference
from deterministic_parser.schemas.invoice.billingo.v0001 import labels
from deterministic_parser.schemas.invoice.billingo.v0001.frame import ITALIC, LEFT, LINE, SMALL
from deterministic_parser.schemas.invoice.billingo.v0001.title import DOCUMENT_NUMBER

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0001.table import Table
    from deterministic_parser.schemas.text_flow import TextFlow

TOTALS_TO_LABEL = 26
LABEL_TO_TEXT = 15.4
# With an empty line between two paragraphs or without.
LINES = (LINE, 2 * LINE)
TEXT_TO_STAMP = 26.4
LABEL_TO_STAMP = 24
STAMP_TOLERANCE = 1.2
STYLE = CommentStyle(ITALIC, LABEL_TO_TEXT, LINES, TEXT_TO_STAMP, LABEL_TO_STAMP, STAMP_TOLERANCE)
WIDTH = 514.3
REFERENCE = ReferenceStyle(ITALIC, DOCUMENT_NUMBER, WIDTH)
COMMENT_LABELS = CommentLabels(labels.LABELS, labels.OTHER_LABELS, labels.CLEAR_IN_COMMENT)


def find_comment(table: Table, flow: TextFlow) -> Comment:
    """Finds the label, on the same page or at the top of the next one, with what stands below it."""
    label = find_label(table.rest)
    if label is None or not is_text_from(label, LEFT, SMALL):
        return NO_COMMENT
    if not is_next(table.last, label, (TOTALS_TO_LABEL,), flow):
        return NO_COMMENT
    return collect_comment(table.rest, STYLE, flow)


def read_comment(reader: Reader, comment: Comment) -> None:
    """Reads the comment without the reference to another document, which has a field of its own."""
    if claim_comment(reader, comment, labels.COMMENT):
        lines = read_reference(reader, comment.lines, labels.REFERENCES, REFERENCE)
        read_text(reader, lines, COMMENT_LABELS)
        read_stamp(reader, comment.stamp, labels.PAID)
