"""Reads the comment below the totals, which can go on on the next pages, and the slanted stamp below it."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.billingo.geometry import (
    follows,
    goes_on,
    has_size,
    is_near,
    is_text,
    is_text_from,
    is_wrapped,
)
from deterministic_parser.schemas.invoice.billingo.titles import join_number
from deterministic_parser.schemas.invoice.billingo.v0001 import labels
from deterministic_parser.schemas.invoice.billingo.v0001.frame import ITALIC, LEFT, LINE, SMALL, USUAL
from deterministic_parser.schemas.invoice.billingo.v0001.title import DOCUMENT_NUMBER

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0001.table import Table
    from deterministic_parser.schemas.text_flow import TextFlow

WIDTH = 514.3
# From the top of one line to the top of the next, with an empty one between two paragraphs or without.
TOTALS_TO_LABEL = 26
LABEL_TO_TEXT = 15.4
LINES = (LINE, 2 * LINE)
# From the top of the last line to the middle of the stamp.
TEXT_TO_STAMP = 26.4
LABEL_TO_STAMP = 24
STAMP_LEFT = 47.6
STAMP_TOLERANCE = 1.2
STAMP_WORD = r"^[^\W\d_]+$"
# A slanted word is higher than its letters.
SLANTED_HEIGHT = 1.4


class Comment(NamedTuple):
    """What stands below the totals."""

    label: Text | None
    lines: Lines
    stamp: Text | None


class Reference(NamedTuple):
    """The number of another document, which the service writes into the first line of the comment."""

    wording: Text
    label: Label
    parts: Lines
    number: str
    # The lines of the comment without it.
    rest: Lines


def find_comment(table: Table, flow: TextFlow) -> Comment:
    """Finds the lines as long as each follows the one before, on the same page or at the top of the next one."""
    stamps = [line for line in table.rest if _is_slanted(line)]
    straight = [line for line in table.rest if not _is_slanted(line)]
    if not straight or not _is_label(table.last, straight[0], flow):
        return Comment(None, (), None)
    label, *below = straight
    lines: list[Text] = []
    above = label
    distances: Sequence[float] = (LABEL_TO_TEXT,)
    for line in below:
        is_in_place = is_text_from(line, LEFT, ITALIC)
        if not is_in_place or not _is_next(above, line, distances, flow):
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
    if reference and document.label(reference.wording, reference.label):
        number = reference.number
        document.data.read("other_document_number", *reference.parts, convert=lambda _: number)
        lines = reference.rest
    read_free_text(document, "comment", lines, clear=labels.CLEAR_LABELS)
    stamp = comment.stamp
    document.data.read("stamp", stamp)
    if stamp and not labels.PAID.is_known(stamp.text):
        message = f'"{stamp.text}" is not a known stamp. It may change what the document is worth.'
        document.warn("unknown_message", message, stamp)


def _is_slanted(line: Text) -> bool:
    return line.bottom - line.top > SLANTED_HEIGHT * line.size


def _is_label(above: Text, line: Text, flow: TextFlow) -> bool:
    is_in_place = is_text_from(line, LEFT, SMALL)
    return is_in_place and _is_next(above, line, (TOTALS_TO_LABEL,), flow)


def _is_next(above: Text, line: Text, distances: Sequence[float], flow: TextFlow) -> bool:
    if follows(above, line, *distances):
        return True
    return flow.goes_on(above, line, max(distances))


def _is_below(above: Text, stamp: Text) -> bool:
    """Tells whether a word is where the stamp must be. Its middle stays, whatever its length is."""
    distance = LABEL_TO_STAMP if has_size(above, SMALL) else TEXT_TO_STAMP
    if stamp.page != above.page or not is_near(stamp.left, STAMP_LEFT):
        return False
    middle = (stamp.top + stamp.bottom) / 2
    is_in_place = is_near(middle, above.top + distance, STAMP_TOLERANCE)
    return is_in_place and is_text(stamp, USUAL) and bool(stamp.search(STAMP_WORD))


def _find_reference(lines: Lines) -> Reference | None:
    """Finds a known wording at the start or the end of the first line, with a number beside it or below it."""
    if not lines:
        return None
    first = lines[0]
    found = [(label, first.find_words(label)) for label in labels.REFERENCES]
    references = [_take_reference(label, wording, lines) for label, wording in found if wording]
    return next(filter(None, references), None)


def _take_reference(label: Label, wording: Text, lines: Lines) -> Reference | None:
    first, *others = lines
    beside = first.leave_out(wording)
    parts = [beside] if beside else _take_number(first, others)
    rest = others if beside else others[len(parts) :]
    number = join_number(parts, DOCUMENT_NUMBER, WIDTH)
    if number is None or not is_text(wording, ITALIC):
        return None
    return Reference(wording, label, parts, number, rest)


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
