"""Reads the text below the totals: the date of the service, the payment conditions and notes."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.digistore24.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import LINE
from deterministic_parser.schemas.invoice.digistore24.v0001.labels import (
    CONDITIONS,
    SERVICE_DATE,
    has_label,
    starts_with,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame

# In units of the usual font size: three or five empty lines are below the totals, and one or two between paragraphs.
CLOSING_DISTANCES = (4 * LINE, 6 * LINE)
PARAGRAPH_DISTANCES = (2 * LINE, 3 * LINE)
# A browser does not break a paragraph with so few lines, because no line may stand alone.
KEPT_LINES = 3


def read_closing(document: Document, frame: Frame, above: Text, lines: Sequence[Text]) -> None:
    """Reads the paragraphs, if every line is where a line of them must be."""
    paragraphs = _find_paragraphs(document, frame, above, lines)
    notes = [line for paragraph in paragraphs for line in paragraph]
    if notes and starts_with(notes[0], SERVICE_DATE):
        _read_service_date(document, notes[0])
        notes = notes[1:]
    conditions = _find_conditions(paragraphs)
    if conditions:
        _read_conditions(document, conditions)
        notes = [line for line in notes if line not in conditions]
    # A label at another place, or a second one, may be a part of a text or not.
    if not any(map(has_label, notes)):
        document.data.read("notes", *notes)


def _find_paragraphs(
    document: Document,
    frame: Frame,
    above: Text,
    lines: Sequence[Text],
) -> list[list[Text]]:
    """Groups the lines, or returns nothing if one is not at its place. A new page starts a new group."""
    paragraphs: list[list[Text]] = []
    distances = CLOSING_DISTANCES
    for place, line in enumerate(lines):
        is_near = frame.follows(above, line, LINE)
        rest = lines[place:]
        if paragraphs and is_near and line.page == above.page:
            paragraphs[-1].append(line)
        elif _starts_paragraph(document, frame, (above, *rest), distances):
            paragraphs.append([line])
        else:
            return []
        above = line
        distances = PARAGRAPH_DISTANCES
    are_texts = all(map(frame.is_text, lines))
    return paragraphs if are_texts else []


def _starts_paragraph(document: Document, frame: Frame, lines: Sequence[Text], distances: Sequence[float]) -> bool:
    """Tells whether a paragraph starts below the first of the lines, or on the page after it if it had no space."""
    above, first, *_ = lines
    start = [first]
    for before, line in pairwise(lines[1 : KEPT_LINES + 1]):
        is_same_page = before.page == line.page
        if not is_same_page or not frame.follows(before, line, LINE):
            break
        start.append(line)
    whole = document.pages[first.page - 1].pick(start)
    return frame.follows(above, whole, *distances)


def _find_conditions(paragraphs: Sequence[list[Text]]) -> list[Text] | None:
    """Finds the paragraph that starts with the label, if it is certain where it ends."""
    found = [paragraph for paragraph in paragraphs if starts_with(paragraph[0], CONDITIONS)]
    if len(found) != 1:
        return None
    conditions = found[0]
    last = conditions[-1]
    lines = [line for paragraph in paragraphs for line in paragraph]
    place = lines.index(last)
    following = lines[place + 1 :]
    # Nobody can tell whether the text at the top of the next page continues the conditions.
    is_cut = bool(following) and following[0].page != last.page
    # A label below them is not a part of them for certain.
    is_unclear = is_cut or any(map(has_label, conditions[1:]))
    return None if is_unclear else conditions


def _read_service_date(document: Document, line: Text) -> None:
    label = line.find_words(SERVICE_DATE)
    if label and document.label(label, SERVICE_DATE):
        day = line.within(left=label.right)
        document.data.read("service_date", day, convert=parse_date)


def _read_conditions(document: Document, lines: Sequence[Text]) -> None:
    first, *others = lines
    label = first.find_words(CONDITIONS)
    rest = first.within(left=label.right) if label else first
    if not has_label(rest) and document.label(label, CONDITIONS):
        document.data.read("payment_conditions", rest, *others)
