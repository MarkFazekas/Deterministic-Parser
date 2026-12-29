"""Finds and reads the comment below the totals, and the slanted stamp below it."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text, warn_about_line
from deterministic_parser.schemas.invoice.billingo.geometry import follows, is_near, is_text, is_text_from

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.text_flow import TextFlow

STAMP_LEFT = 47.6
STAMP_SIZE = 10.2
STAMP_TOLERANCE = 1.4
STAMP_WORD = r"^[^\W\d_]+$"
# A slanted word is higher than its letters.
SLANTED_HEIGHT = 1.4
# What follows a word of a label that is a part of a sentence, as in "Buyers like it" and "Seller, Kim".
SENTENCE = r"\w|\s*[&,\u2013\u2014-]?\s*[^\W\d_]"


class Comment(NamedTuple):
    """What stands below the totals."""

    label: Text | None
    lines: Lines
    stamp: Text | None


class CommentStyle(NamedTuple):
    """The measures of the comment in one design. A distance to a line is from the top of the one above to its top."""

    size: float
    label_to_text: float
    lines: Sequence[float]
    # From the top of the last line, or of the label without a text, to the middle of the stamp.
    text_to_stamp: float
    label_to_stamp: float


NO_COMMENT = Comment(None, (), None)


def is_slanted(line: Text) -> bool:
    """Tells whether a line is a stamp, and not a part of the text."""
    return line.bottom - line.top > SLANTED_HEIGHT * line.size


def find_label(rest: Lines) -> Text | None:
    """Finds the first line that is no stamp, which may be the label."""
    return next((line for line in rest if not is_slanted(line)), None)


def is_next(above: Text, line: Text, distances: Sequence[float], flow: TextFlow | None) -> bool:
    """Tells whether a line follows the one before, on the same page or, with a flow, at the top of the next one."""
    if follows(above, line, *distances):
        return True
    return flow is not None and flow.goes_on(above, line, max(distances))


def collect_comment(rest: Lines, style: CommentStyle, flow: TextFlow | None = None) -> Comment:
    """Collects the label, the lines below it as long as each follows the one before, and the stamp below the last."""
    label, *below = [line for line in rest if not is_slanted(line)]
    lines: list[Text] = []
    above = label
    distances: Sequence[float] = (style.label_to_text,)
    for line in below:
        is_in_place = is_text_from(line, label.left, style.size)
        if not is_in_place or not is_next(above, line, distances, flow):
            break
        lines.append(line)
        above, distances = line, style.lines
    distance = style.text_to_stamp if lines else style.label_to_stamp
    return Comment(label, lines, _find_stamp(rest, above, distance))


def claim_comment(reader: Reader, comment: Comment, label: Label) -> bool:
    """Claims the label of a comment that has a text or a stamp."""
    if comment.label is None or not (comment.lines or comment.stamp):
        return False
    return reader.claim(comment.label, label)


def read_text(reader: Reader, lines: Lines, known: Iterable[Label], clear: Iterable[Label]) -> None:
    """Reads the lines, unless one may belong to another part of the document.

    A known label counts at the start of a line, and a clear one anywhere. In a known language, a line such as
    "Order: 17" is the seller's own text, so only a known label is a warning.
    """
    if reader.is_foreign:
        read_free_text(reader.document, "comment", lines, clear=clear)
        return
    start = _match_start(known)
    refused = f"{start}(?!{SENTENCE})"
    has_label = any(line.search(refused) for line in lines)
    if has_label or any(_has_words(line, clear) for line in lines):
        return
    reader.document.data.read("comment", *lines)
    for line in lines:
        if line.search(rf"{start}(?!\w).*[0-9]"):
            warn_about_line(reader.document, line)


def read_stamp(reader: Reader, stamp: Text | None, paid: Label) -> None:
    """Reads the stamp with a warning if nobody knows what it means."""
    document = reader.document
    document.data.read("stamp", stamp)
    if stamp and not paid.is_known(stamp.text):
        message = f'"{stamp.text}" is not a known stamp. It may change what the document is worth.'
        document.warn("unknown_message", message, stamp)


def _find_stamp(rest: Lines, above: Text, distance: float) -> Text | None:
    stamps = list(filter(is_slanted, rest))
    # A second one is no stamp of the layout.
    if len(stamps) != 1:
        return None
    return stamps[0] if _is_below(above, stamps[0], distance) else None


def _is_below(above: Text, stamp: Text, distance: float) -> bool:
    """Tells whether a word is where the stamp must be. Its middle stays, whatever its length is."""
    if stamp.page != above.page or not is_near(stamp.left, STAMP_LEFT):
        return False
    middle = (stamp.top + stamp.bottom) / 2
    if not is_near(middle, above.top + distance, STAMP_TOLERANCE):
        return False
    return is_text(stamp, STAMP_SIZE) and stamp.search(STAMP_WORD) is not None


def _has_words(line: Text, labels: Iterable[Label]) -> bool:
    return any(line.find_words(label, any_case=True) for label in labels)


def _match_start(labels: Iterable[Label]) -> str:
    """Returns a pattern for a label at the start of a line."""
    wordings = [wording.rstrip(":") for label in labels for wording in label.wordings]
    known = "|".join(map(re.escape, wordings))
    return rf"^[\W_]*(?i:{known})"
