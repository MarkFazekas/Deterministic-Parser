"""Reads the terms, which are the last text of the receipt."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import LINE
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.labels import TERMS, has_label
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import Frame

# From the top of the last total to the top of the heading.
TOTAL_TO_TERMS = 49.06
# The heading can start this much lower at the top of a page, because of the space above it.
LOWEST_START = 40


def read_terms(document: Document, frame: Frame, above: Text, lines: Sequence[Text]) -> None:
    """Reads the heading below the last total and the lines below it.

    The terms are free text, so another heading does not change what they are. On the page of the total its place is
    certain, but at the top of the next page only the wording tells it from another text.

    An empty line ends them, because no document shows one, and a stray text could stand below it.
    """
    if not lines:
        return
    heading, *others = lines
    is_near = frame.is_below(above, heading, TOTAL_TO_TERMS)
    if TERMS.is_known(heading.text):
        is_near = is_near or frame.is_first(above, heading, LOWEST_START)
    if not is_near or not _is_line(frame, heading):
        return
    terms = _take_terms(document, frame, heading, others)
    if not terms or any(map(has_label, terms)):
        return
    if document.label_by_place(heading, TERMS):
        document.data.read("terms", *terms)
        warn_about_labels(document, terms)


def _is_line(frame: Frame, line: Text) -> bool:
    return frame.is_text(line) and frame.is_near(line.left, frame.left)


def _take_terms(document: Document, frame: Frame, heading: Text, lines: Sequence[Text]) -> list[Text]:
    """Takes the lines that follow each other, at the next page only if the one before is full."""
    flow = TextFlow.between(document.pages, frame.margins)
    distance = LINE * frame.unit
    terms: list[Text] = []
    before = heading
    for line in lines:
        is_next = frame.is_below(before, line, LINE)
        if frame.is_first(before, line):
            is_next = flow.goes_on(before, line, distance)
        if not is_next or not _is_line(frame, line):
            break
        terms.append(line)
        before = line
    return terms
