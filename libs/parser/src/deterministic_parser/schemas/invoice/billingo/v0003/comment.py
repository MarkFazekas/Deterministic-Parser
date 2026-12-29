"""Reads the comment below the totals, which can go on on the next pages, and the slanted stamp below it."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import follows, is_near, is_text, is_text_from
from deterministic_parser.schemas.invoice.billingo.v0003 import labels
from deterministic_parser.schemas.invoice.billingo.v0003.frame import LEFT, SMALL

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0003.table import Table
    from deterministic_parser.schemas.text_flow import TextFlow

# From the top of one line to the top of the next, with an empty one between two paragraphs or without.
TOTAL_TO_LABEL = 43.1
LABEL_TO_TEXT = 11
LINES = (10.8, 21.5)
# From the top of the last line, or of the label if there is none, to the middle of the stamp.
TEXT_TO_STAMP = 25.2
LABEL_TO_STAMP = 24.4
STAMP_SIZE = 10.2
STAMP_LEFT = 47.6
STAMP_TOLERANCE = 1.2
STAMP_WORD = r"^[^\W\d_]+$"
# A label, three lines and a stamp.
SHORT_COMMENT = 5
# A slanted word is higher than its letters.
SLANTED_HEIGHT = 1.4
# The seller of some originals writes a registration number into the comment, so that one is no sign of another part.
OTHER_LABELS = tuple(label for label in labels.LABELS if label != labels.REGISTRATION_NUMBER)


class Comment(NamedTuple):
    """What stands below the totals."""

    label: Text | None
    lines: Lines
    stamp: Text | None


def find_comment(table: Table, flow: TextFlow) -> Comment:
    """Finds the lines as long as each follows the one before, on the same page or at the top of the next one."""
    straight = [line for line in table.rest if not _is_slanted(line)]
    total = table.totals[-1].label
    if not _is_label(total, _take_start(table.rest), flow):
        return Comment(None, (), None)
    label, *below = straight
    lines: list[Text] = []
    above = label
    distances: Sequence[float] = (LABEL_TO_TEXT,)
    for line in below:
        is_text_line = is_text_from(line, LEFT, SMALL)
        if not is_text_line or not _is_next(above, line, distances, flow):
            break
        lines.append(line)
        above, distances = line, LINES
    distance = TEXT_TO_STAMP if lines else LABEL_TO_STAMP
    return Comment(label, lines, _find_stamp(table, above, distance))


def read_comment(reader: Reader, comment: Comment) -> None:
    """Reads the comment, unless a line of it may belong to another part of the document.

    An unknown label in it gives no warning, because most originals have a line such as "Number: 17" there.
    """
    document = reader.document
    if comment.label is None or not (comment.lines or comment.stamp):
        return
    if not reader.claim(comment.label, labels.COMMENT):
        return
    if not any(map(_has_label, comment.lines)):
        document.data.read("comment", *comment.lines)
    stamp = comment.stamp
    document.data.read("stamp", stamp)
    if stamp and not labels.PAID.is_known(stamp.text):
        message = f'"{stamp.text}" is not a known stamp. It may change what the document is worth.'
        document.warn("unknown_message", message, stamp)


def _take_start(rest: Lines) -> Lines:
    """Takes the label with what always moves to the next page together with it: a line, or all of a short comment."""
    return rest if len(rest) <= SHORT_COMMENT else rest[:2]


def _find_stamp(table: Table, above: Text, distance: float) -> Text | None:
    stamps = [line for line in table.rest if _is_slanted(line)]
    # A second one is no stamp of the layout.
    if len(stamps) != 1:
        return None
    stamp = stamps[0]
    return stamp if _is_below(above, stamp, distance) else None


def _is_slanted(line: Text) -> bool:
    return line.bottom - line.top > SLANTED_HEIGHT * line.size


def _is_label(above: Text, block: Lines, flow: TextFlow) -> bool:
    """Tells whether the first line of a block is the label, which can be on the next page if the block had no space."""
    label = next(iter(block), above)
    if _is_slanted(label) or not is_text_from(label, LEFT, SMALL):
        return False
    if follows(above, label, TOTAL_TO_LABEL):
        return True
    return label.page != above.page and flow.can_start(above, block, TOTAL_TO_LABEL)


def _is_next(above: Text, line: Text, distances: Sequence[float], flow: TextFlow) -> bool:
    if follows(above, line, *distances):
        return True
    return flow.goes_on(above, line, max(distances))


def _is_below(above: Text, stamp: Text, distance: float) -> bool:
    """Tells whether a word is where the stamp must be. Its middle stays, whatever its length is."""
    if stamp.page != above.page or not is_near(stamp.left, STAMP_LEFT):
        return False
    middle = (stamp.top + stamp.bottom) / 2
    if not is_near(middle, above.top + distance, STAMP_TOLERANCE):
        return False
    return is_text(stamp, STAMP_SIZE) and stamp.search(STAMP_WORD) is not None


def _has_label(line: Text) -> bool:
    """Tells whether a line has a label that nobody writes into a comment, or starts with any other one."""
    if any(line.find_words(label, any_case=True) for label in labels.CLEAR_LABELS):
        return True
    wordings = [wording.rstrip(":") for label in OTHER_LABELS for wording in label.wordings]
    starts = "|".join(map(re.escape, wordings))
    return line.search(rf"^(?i:{starts})\s*(?::|$)") is not None
