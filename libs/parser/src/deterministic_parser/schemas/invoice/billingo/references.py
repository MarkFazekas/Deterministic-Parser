"""Reads the number of another document, which the service writes into the first line of the comment."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.codes import USUAL_NUMBER
from deterministic_parser.schemas.invoice.billingo.geometry import goes_on, is_text, is_wrapped
from deterministic_parser.schemas.invoice.billingo.titles import join_number
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader


class ReferenceStyle(NamedTuple):
    """What a number of another document looks like in one design."""

    size: float
    # The form of a number, and the width that a line can fill.
    form: str
    width: float


class Reference(NamedTuple):
    """The number of another document, with the words that say what it is."""

    wording: Text
    parts: Lines
    number: str
    # The lines of the comment without it.
    rest: Lines


def read_reference(reader: Reader, lines: Lines, labels: Iterable[Label], style: ReferenceStyle) -> Lines:
    """Reads the number beside or below a known wording in the first line, and returns the lines without both."""
    for label in labels:
        found = _find_reference(lines, label, style)
        if found and reader.document.label(found.wording, label):
            _read_number(reader, found)
            return found.rest
    return lines


def _read_number(reader: Reader, reference: Reference) -> None:
    number, document = reference.number, reader.document
    document.data.read("other_document_number", *reference.parts, convert=lambda _: number)
    warn_about_form(document, reference.parts[0], "the number of a document", USUAL_NUMBER, number)


def _find_reference(lines: Lines, label: Label, style: ReferenceStyle) -> Reference | None:
    first = lines[0] if lines else None
    wording = first.find_words(label) if first else None
    if not first or not wording:
        return None
    others = lines[1:]
    beside = first.leave_out(wording)
    parts = [beside] if beside else _take_number(first, others, style.width)
    number = join_number(parts, style.form, style.width)
    if number is None or not is_text(wording, style.size):
        return None
    rest = others if beside else others[len(parts) :]
    return Reference(wording, parts, number, rest)


def _take_number(words: Text, others: Lines, width: float) -> Lines:
    """Takes the number below the words, if it had no space beside them, with the lines on which it goes on."""
    if not others or not is_wrapped(words, others[0], width):
        return ()
    parts = [others[0]]
    for pair in pairwise(others):
        if not goes_on(*pair, width):
            break
        parts.append(pair[1])
    return parts
