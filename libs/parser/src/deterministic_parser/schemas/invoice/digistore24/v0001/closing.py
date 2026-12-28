"""Reads the text below the totals: the date of the service, the payment conditions and notes."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.digistore24.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import LINE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame

SERVICE_DATE = Label("service date", "Date of service performance:")
CONDITIONS = Label("payment conditions", "You have agreed to the following payment conditions:")
CLOSING_LABELS = (SERVICE_DATE, CONDITIONS)
# In units of the usual font size: three or five empty lines are below the totals, and one or two between paragraphs.
CLOSING_DISTANCES = (4 * LINE, 6 * LINE)
PARAGRAPH_DISTANCES = (2 * LINE, 3 * LINE)


def read_closing(document: Document, frame: Frame, above: Text, lines: Sequence[Text]) -> None:
    """Reads the paragraphs, if every line is where a line of them must be."""
    paragraphs = _find_paragraphs(frame, above, lines)
    notes = [line for paragraph in paragraphs for line in paragraph]
    if notes and _starts_with(notes[0], SERVICE_DATE):
        _read_service_date(document, notes[0])
        notes = notes[1:]
    conditions = _find_conditions(paragraphs)
    if conditions:
        _read_conditions(document, conditions)
        notes = [line for line in notes if line not in conditions]
    # A label at another place, or a second one, may be a part of a text or not.
    if not any(map(_has_label, notes)):
        document.data.read("notes", *notes)


def _find_paragraphs(frame: Frame, above: Text, lines: Sequence[Text]) -> list[list[Text]]:
    """Groups the lines, or returns nothing if one is not at its place. A new page starts a new group."""
    paragraphs: list[list[Text]] = []
    distances = CLOSING_DISTANCES
    for line in lines:
        is_near = frame.follows(above, line, LINE)
        if paragraphs and is_near and line.page == above.page:
            paragraphs[-1].append(line)
        elif frame.follows(above, line, *distances):
            paragraphs.append([line])
        else:
            return []
        above = line
        distances = PARAGRAPH_DISTANCES
    are_texts = all(map(frame.is_text, lines))
    return paragraphs if are_texts else []


def _find_conditions(paragraphs: Sequence[list[Text]]) -> list[Text] | None:
    """Finds the paragraph that starts with the label, if it is certain where it ends."""
    found = [paragraph for paragraph in paragraphs if _starts_with(paragraph[0], CONDITIONS)]
    if len(found) != 1:
        return None
    conditions = found[0]
    last = conditions[-1]
    lines = [line for paragraph in paragraphs for line in paragraph]
    place = lines.index(last)
    following = lines[place + 1 :]
    # Nobody can tell whether the text at the top of the next page continues the conditions.
    is_cut = bool(following) and following[0].page != last.page
    return None if is_cut else conditions


def _starts_with(line: Text, label: Label) -> bool:
    found = line.find_words(label)
    return found is not None and found.left == line.left


def _has_label(line: Text) -> bool:
    return any(_starts_with(line, label) for label in CLOSING_LABELS)


def _read_service_date(document: Document, line: Text) -> None:
    label = line.find_words(SERVICE_DATE)
    if label and document.label(label, SERVICE_DATE):
        day = line.within(left=label.right)
        document.data.read("service_date", day, convert=parse_date)


def _read_conditions(document: Document, lines: Sequence[Text]) -> None:
    first, *others = lines
    label = first.find_words(CONDITIONS)
    if label and document.label(label, CONDITIONS):
        rest = first.within(left=label.right)
        document.data.read("payment_conditions", rest, *others)
