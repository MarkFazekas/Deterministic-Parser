"""Reads the paragraphs below the tables: the addresses of the shop, and how to reach its support."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.shift_network.v0001.frame import CLOSING as CLOSING_SIZE
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import CLOSING_START
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import CLOSING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame

# In units of the usual font size, from the top of one line to the top of the next.
TABLE_TO_CLOSING = 4.851
PARAGRAPH = 2.333
CLOSING_LINE = 1.25
# At the top of a page, the space above a paragraph may be kept or not.
PAGE_TOP_TOLERANCE = 1
# A line that is shorter than this has space for the next word.
WIDTH = 53.9
URL = r"https?://\S+"
# The addresses have no space, so a text beside them is noticed.
PATTERNS = (
    ("access_url", URL),
    ("offers_url", URL),
    ("contact_email", r"[^\s@]+@[^\s@]+"),
    ("contact_phone", r"[-+(). /]*(?:[0-9][-+(). /]*){5,}"),
)
# A phone number may have the same marks as a date.
DATES = (
    re.compile(r"[0-9]{1,2}([-./])\s?[0-9]{1,2}\1\s?(?:[0-9]{2}){1,2}"),
    re.compile(r"[0-9]{4}([-./])\s?[0-9]{1,2}\1\s?[0-9]{1,2}"),
)


class Paragraph(NamedTuple):
    """A label, and the lines of its value."""

    name: str
    label: Label
    wording: Text
    lines: list[Text]

    @property
    def has_value(self) -> bool:
        """Tells whether the lines are a value of the right kind."""
        pattern = dict(PATTERNS)[self.name]
        # An address goes on in the next line without a space.
        joined = "".join(line.text for line in self.lines if line)
        is_date = any(form.fullmatch(joined.strip()) for form in DATES)
        return re.fullmatch(pattern, joined) is not None and not is_date


def read_closing(document: Document, frame: Frame, above: Text, lines: Sequence[Text]) -> None:
    """Reads the paragraphs, if every line is where a line of them must be."""
    paragraphs = _find_paragraphs(frame, above, lines)
    order = [name for name, _ in PATTERNS]
    places = [order.index(paragraph.name) for paragraph in paragraphs]
    if places != sorted(set(places)):
        return
    for paragraph in paragraphs:
        if paragraph.has_value and document.label(paragraph.wording, paragraph.label):
            document.data.read(paragraph.name, *paragraph.lines)


def _find_paragraphs(frame: Frame, above: Text, lines: Sequence[Text]) -> list[Paragraph]:
    """Groups the lines, or returns nothing if one is not at its place."""
    paragraphs: list[Paragraph] = []
    distance = TABLE_TO_CLOSING
    for line in lines:
        paragraph = _find_label(line)
        if paragraph and _is_near(frame, above, line, distance):
            paragraphs.append(paragraph)
        elif paragraphs and not paragraph and _continues(frame, above, line):
            paragraphs[-1].lines.append(line)
        else:
            return []
        above = line
        distance = PARAGRAPH
    are_texts = all(frame.is_text(part, CLOSING_START, CLOSING_SIZE) for part in lines)
    return paragraphs if are_texts else []


def _is_near(frame: Frame, above: Text, line: Text, distance: float) -> bool:
    """Tells whether a line stands this far below another one, or at the top of the next page."""
    if line.page == above.page + 1:
        return frame.is_first(line, tolerance=PAGE_TOP_TOLERANCE)
    return frame.follows(above, line, distance)


def _continues(frame: Frame, above: Text, line: Text) -> bool:
    if not _is_near(frame, above, line, CLOSING_LINE):
        return False
    return frame.is_wrapped(above, line, WIDTH)


def _find_label(line: Text) -> Paragraph | None:
    """Finds the label with which a line starts."""
    for name, label in CLOSING:
        wording = line.find_words(label)
        if wording and wording.left == line.left:
            return Paragraph(name, label, wording, [line.within(left=wording.right)])
    return None
