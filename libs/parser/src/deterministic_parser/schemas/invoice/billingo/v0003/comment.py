"""Reads the comment below the totals, which can go on on the next pages, and the slanted stamp below it."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.comment import (
    NO_COMMENT,
    Comment,
    CommentLabels,
    CommentStyle,
    claim_comment,
    collect_comment,
    is_slanted,
    read_stamp,
    read_text,
)
from deterministic_parser.schemas.invoice.billingo.geometry import follows, is_text_from
from deterministic_parser.schemas.invoice.billingo.v0003 import labels
from deterministic_parser.schemas.invoice.billingo.v0003.frame import LEFT, SMALL

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0003.table import Table
    from deterministic_parser.schemas.text_flow import TextFlow

TOTAL_TO_LABEL = 43.1
LABEL_TO_TEXT = 11
# With an empty line between two paragraphs or without.
LINES = (10.8, 21.5)
TEXT_TO_STAMP = 25.2
LABEL_TO_STAMP = 24.4
STAMP_TOLERANCE = 1.2
STYLE = CommentStyle(SMALL, LABEL_TO_TEXT, LINES, TEXT_TO_STAMP, LABEL_TO_STAMP, STAMP_TOLERANCE)
# A label, three lines and a stamp.
SHORT_COMMENT = 5
# The seller of some originals writes a registration number into the comment, so that one is no sign of another part.
COMMENT_LABELS = CommentLabels(labels.OTHER_LABELS, labels.OTHER_LABELS, labels.CLEAR_IN_COMMENT)


def find_comment(table: Table, flow: TextFlow) -> Comment:
    """Finds the label, on the same page or at the top of the next one, with what stands below it."""
    label = next(iter(table.rest), None)
    if label is None or is_slanted(label):
        return NO_COMMENT
    if not is_text_from(label, LEFT, SMALL):
        return NO_COMMENT
    if not _is_below_total(table.totals[-1].label, table.rest, flow):
        return NO_COMMENT
    return collect_comment(table.rest, STYLE, flow)


def read_comment(reader: Reader, comment: Comment) -> None:
    """Reads the comment, unless a line of it may belong to another part of the document."""
    if claim_comment(reader, comment, labels.COMMENT):
        read_text(reader, comment.lines, COMMENT_LABELS)
        read_stamp(reader, comment.stamp, labels.PAID)


def _is_below_total(total: Text, rest: Lines, flow: TextFlow) -> bool:
    """Tells whether the label follows the total. It can be on the next page if the comment had no space."""
    label = rest[0]
    if follows(total, label, TOTAL_TO_LABEL):
        return True
    if label.page == total.page:
        return False
    # A line, or all of a short comment, always moves to the next page together with the label.
    start = rest if len(rest) <= SHORT_COMMENT else rest[:2]
    return flow.can_start(total, start, TOTAL_TO_LABEL)
