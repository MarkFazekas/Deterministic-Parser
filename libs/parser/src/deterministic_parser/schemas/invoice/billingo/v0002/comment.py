"""Reads the comment below the totals, and the slanted stamp below it."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text, warn_about_line
from deterministic_parser.schemas.invoice.billingo.geometry import (
    follows,
    goes_on,
    is_near,
    is_text,
    is_text_from,
    is_wrapped,
)
from deterministic_parser.schemas.invoice.billingo.titles import join_number
from deterministic_parser.schemas.invoice.billingo.v0002 import labels
from deterministic_parser.schemas.invoice.billingo.v0002.frame import LEFT, SMALL
from deterministic_parser.schemas.invoice.billingo.v0002.title import DOCUMENT_NUMBER

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0002.table import Table

WIDTH = 518
# From the top of one line to the top of the next, with an empty one between two paragraphs or without.
TOTALS_TO_LABEL = 26.5
# If the currency of the total is on a line of its own.
CURRENCY_TO_LABEL = 44
LABEL_TO_TEXT = 11.2
LINE = 10.8
LINES = (LINE, 2 * LINE)
# From the top of the last line, or of the label without a text, to the middle of the stamp.
TEXT_TO_STAMP = 25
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


class Reference(NamedTuple):
    """The number of another document, which the service writes into the first line of the comment."""

    wording: Text
    parts: Lines
    number: str
    # The lines of the comment without it.
    rest: Lines


def find_comment(table: Table) -> Comment:
    """Finds the lines as long as each follows the one before. No known document has one that starts on another page."""
    stamps = [line for line in table.rest if _is_slanted(line)]
    straight = [line for line in table.rest if not _is_slanted(line)]
    if not straight or not _is_label(table, straight[0]):
        return Comment(None, (), None)
    label, *below = straight
    lines: list[Text] = []
    above = label
    distances: Sequence[float] = (LABEL_TO_TEXT,)
    for line in below:
        is_in_place = is_text_from(line, LEFT, SMALL)
        if not is_in_place or not follows(above, line, *distances):
            break
        lines.append(line)
        above, distances = line, LINES
    stamp = stamps[0] if len(stamps) == 1 else None
    if stamp and not _is_below(above, stamp):
        stamp = None
    return Comment(label, lines, stamp)


def read_comment(reader: Reader, comment: Comment) -> None:
    """Reads the comment without the reference to another document, which has a field of its own."""
    document = reader.document
    if comment.label is None or not (comment.lines or comment.stamp):
        return
    if not reader.claim(comment.label, labels.COMMENT):
        return
    lines = comment.lines
    reference = _find_reference(lines)
    if reference and document.label(reference.wording, labels.REFERENCE):
        number = reference.number
        document.data.read("other_document_number", *reference.parts, convert=lambda _: number)
        lines = reference.rest
    _read_text(reader, lines)
    stamp = comment.stamp
    document.data.read("stamp", stamp)
    if stamp and not labels.PAID.is_known(stamp.text):
        message = f'"{stamp.text}" is not a known stamp. It may change what the document is worth.'
        document.warn("unknown_message", message, stamp)


def _is_slanted(line: Text) -> bool:
    return line.bottom - line.top > SLANTED_HEIGHT * line.size


def _is_label(table: Table, line: Text) -> bool:
    distance = CURRENCY_TO_LABEL if table.currency else TOTALS_TO_LABEL
    return is_text_from(line, LEFT, SMALL) and follows(table.last, line, distance)


def _read_text(reader: Reader, lines: Lines) -> None:
    """Reads the lines. In a known language, one such as "Order: 17" is usual, so only a known label is a warning."""
    if reader.is_foreign:
        read_free_text(reader.document, "comment", lines, clear=labels.CLEAR_IN_COMMENT)
        return
    start = _match_start()
    refused = f"{start}(?!{SENTENCE})"
    has_label = any(line.search(refused) for line in lines)
    if has_label or any(map(_has_clear_label, lines)):
        return
    reader.document.data.read("comment", *lines)
    for line in lines:
        if line.search(rf"{start}(?!\w).*[0-9]"):
            warn_about_line(reader.document, line)


def _match_start() -> str:
    """Returns a pattern for a label of the schema at the start of a line."""
    wordings = [wording.rstrip(":") for label in labels.LABELS for wording in label.wordings]
    known = "|".join(map(re.escape, wordings))
    return rf"^[\W_]*(?i:{known})"


def _has_clear_label(line: Text) -> bool:
    return any(line.find_words(label, any_case=True) for label in labels.CLEAR_IN_COMMENT)


def _is_below(above: Text, stamp: Text) -> bool:
    """Tells whether a word is where the stamp must be. Its middle stays, whatever its length is."""
    if not is_near(stamp.left, STAMP_LEFT):
        return False
    middle = (stamp.top + stamp.bottom) / 2
    is_in_place = is_near(middle, above.top + TEXT_TO_STAMP, STAMP_TOLERANCE)
    return is_in_place and is_text(stamp, STAMP_SIZE) and bool(stamp.search(STAMP_WORD))


def _find_reference(lines: Lines) -> Reference | None:
    """Finds the known wording in the first line, with a number beside it or below it."""
    if not lines:
        return None
    first, *others = lines
    wording = first.find_words(labels.REFERENCE)
    if wording is None:
        return None
    beside = first.leave_out(wording)
    parts = [beside] if beside else _take_number(first, others)
    rest = others if beside else others[len(parts) :]
    number = join_number(parts, DOCUMENT_NUMBER, WIDTH)
    if number is None or not is_text(wording, SMALL):
        return None
    return Reference(wording, parts, number, rest)


def _take_number(words: Text, others: Lines) -> Lines:
    """Takes the number below the words, if it had no space beside them, with the lines on which it goes on."""
    if not others or not is_wrapped(words, others[0], WIDTH):
        return ()
    parts = [others[0]]
    for pair in pairwise(others):
        if not goes_on(*pair, WIDTH):
            break
        parts.append(pair[1])
    return parts
