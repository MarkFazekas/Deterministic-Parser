"""Reads what is below the total: a legal notice, the provider beside the supplier, and the last lines."""

from functools import partial
from itertools import product, takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.teachable.v0001.flow import (
    PART_DISTANCE,
    count_breaks,
    flatten,
    is_between,
    take_run,
)
from deterministic_parser.schemas.invoice.teachable.v0001.labels import PROVIDER, SUPPLIER, has_known_label
from deterministic_parser.schemas.invoice.teachable.v0001.party import read_party
from deterministic_parser.schemas.spacing import measure_distance

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.teachable.v0001.frame import Frame, Pair
    from deterministic_parser.schemas.invoice.teachable.v0001.table import Total

    Lines = Sequence[Text]

QUESTIONS = "Questions about this payment? Contact"
COPYRIGHT = "©"
# From the last line of the legal notice to the labels.
NOTICE_DISTANCE = (2.2, 2.55)
# From the label of the total to the notice.
NOTICE_START = 4
# The notice wraps at this part of the width of the content.
NOTICE_WIDTH = 0.85


class End(NamedTuple):
    """The lines below the total."""

    notice: Lines
    # The line with the labels and those below it.
    parties: Lines
    last: Lines


class Names(NamedTuple):
    """The names below the label of the provider, and the last lines, which repeat them."""

    school: Lines
    owner: Lines
    contact_note: Lines
    mark: Lines

    @property
    def is_repeated(self) -> bool:
        """Tells whether the last lines have the same two names. A line is missing if its name is."""
        note = flatten(QUESTIONS, *self.school) if self.school else ""
        mark = flatten(COPYRIGHT, *self.owner) if self.owner else ""
        printed = (flatten(*self.contact_note), flatten(*self.mark))
        return printed == (note, mark)


def read_end(document: Document, total: Total, lines: Lines, school: Lines) -> None:
    """Reads everything below the total. The name of the school may also stand at the top of the receipt."""
    frame = total.frame
    end = _split_end(frame, lines)
    if not end.parties:
        return
    _read_notice(document, total, end)
    pairs = _split_parties(frame, end.parties)
    provider, supplier = pairs[0]
    if supplier and document.label(supplier, SUPPLIER):
        column = take_run(frame, (second for _, second in pairs if second))
        read_party(document, frame, "supplier", column[1:])
    if provider and PROVIDER.is_known(provider.text):
        column = take_run(frame, (first for first, _ in pairs if first))
        names = _find_names(frame, column[1:], end.last)
        # The name at the top can be missing, but it cannot be another one.
        possible = ("", flatten(*names.school)) if names else ()
        if names and flatten(*school) in possible:
            document.label(provider, PROVIDER)
            document.variable_text("school_on_top", *school)
            _read_names(document, names)


def _split_end(frame: Frame, lines: Lines) -> End:
    """Finds the line with the labels, and the last lines, which are in the middle."""
    starts = [index for index, line in enumerate(lines) if _has_party_label(line)]
    if not starts:
        return End((), (), ())
    start = starts[0]
    parties = lines[start:]
    below = reversed(parties[1:])
    count = len(list(takewhile(partial(_is_last, frame), below)))
    stop = len(lines) - count
    last = lines[stop:]
    above = lines[stop - 1]
    if last and not _is_apart(above, last[0]):
        last = ()
    return End(lines[:start], lines[start:stop], last)


def _has_party_label(line: Text) -> bool:
    wordings = {cell.text for cell in line.cells}
    return not wordings.isdisjoint((*PROVIDER.wordings, *SUPPLIER.wordings))


def _is_last(frame: Frame, line: Text) -> bool:
    return frame.is_centred(line) and frame.is_usual(line)


def _is_apart(before: Text, line: Text) -> bool:
    """Tells whether a new part of the receipt starts. It may start on the next page."""
    return measure_distance(before, line) >= PART_DISTANCE


def _read_notice(document: Document, total: Total, end: End) -> None:
    """Reads the legal notice above the labels, which is variable text at a certain place."""
    notice = end.notice
    has_label = any(map(has_known_label, notice))
    frame = total.frame
    if not notice or has_label:
        return
    if not _starts_below(frame, total.label, notice):
        return
    wrapping_edge = frame.left + NOTICE_WIDTH * (frame.right - frame.left)
    is_at_the_left = all(_is_at_the_left(frame, line) for line in notice)
    is_one_text = is_at_the_left and count_breaks(frame, notice, wrapping_edge) == 0
    if is_one_text and _is_above(notice[-1], end.parties[0]):
        document.variable_text("legal_notice", *notice)


def _starts_below(frame: Frame, label: Text, notice: Lines) -> bool:
    """Tells whether the notice starts a new part. It is on the next page only if all of it had no space."""
    if notice[0].page == label.page:
        return _is_apart(label, notice[0])
    return frame.flow.can_start(label, notice, NOTICE_START * frame.unit)


def _is_above(notice: Text, labels: Text) -> bool:
    distance = measure_distance(notice, labels)
    return notice.page != labels.page or is_between(distance, NOTICE_DISTANCE)


def _is_at_the_left(frame: Frame, line: Text) -> bool:
    is_usual = line.is_single and frame.is_usual(line)
    return is_usual and frame.is_same(line.left, frame.left)


def _split_parties(frame: Frame, lines: Lines) -> list[Pair]:
    """Separates the provider from the supplier, whose column a legal notice makes narrow."""
    label = lines[0].find_words(SUPPLIER)
    is_second = label is not None and label.left > frame.left
    edge = label.left if label and is_second else frame.second
    return [frame.split(line, edge) for line in lines]


def _find_names(frame: Frame, printed: Lines, last: Lines) -> Names | None:
    """Finds the names of the school and of its owner, which have no labels.

    The last lines repeat both of them, and only this tells which line belongs to which name.
    """
    is_one_text = len(take_run(frame, last)) == len(last)
    if not printed or not is_one_text:
        return None
    pairs = product(_cut(printed), _cut(last))
    choices = [Names(*names, *repeated) for names, repeated in pairs]
    found = [choice for choice in choices if choice.is_repeated]
    return found[0] if len(found) == 1 else None


def _cut(lines: Lines) -> list[tuple[Lines, Lines]]:
    """Cuts the lines into two texts, in every possible way."""
    cuts = range(len(lines) + 1)
    return [(lines[:cut], lines[cut:]) for cut in cuts]


def _read_names(document: Document, names: Names) -> None:
    document.data.read("school", *names.school)
    document.data.read("provider", *names.owner)
    document.variable_text("contact_note", *names.contact_note)
    document.variable_text("copyright", *names.mark)
