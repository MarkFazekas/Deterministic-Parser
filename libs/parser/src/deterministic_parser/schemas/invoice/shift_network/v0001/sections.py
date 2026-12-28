"""Splits the lines below the first header into the three tables, which may continue on the next pages."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import HEADING, HEADING_START, LINE

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame, Heading

# In units of the usual font size, from the top of one line to the top of the next.
HEADER_TO_ROW = 1.787
HEADING_TO_ROW = 1.953
TOTAL_TO_HEADING = 3.463
SECTION_COUNT = 3


class Section(NamedTuple):
    """A table, and its lines that stand where a line of it must be."""

    heading: Text
    lines: list[Text]


def split_sections(document: Document, heading: Heading, lines: Iterable[Text]) -> list[Section]:
    """Finds the tables, and claims their headings where they are repeated on the next page."""
    frame = heading.frame
    sections = [Section(heading.header, [])]
    above = heading.header
    for line in lines:
        if _is_repeated(frame, sections[-1].heading, above, line):
            document.fixed_text(line, line.text)
        elif _starts_section(frame, above, line):
            sections.append(Section(line, []))
        elif _is_in_place(frame, above, line):
            sections[-1].lines.append(line)
        above = line
    if len(sections) != SECTION_COUNT:
        message = f"The document has {len(sections)} tables instead of {SECTION_COUNT}"
        raise SchemaError(message)
    return sections


def _is_repeated(frame: Frame, heading: Text, above: Text, line: Text) -> bool:
    """Tells whether a table goes on at the top of the next page."""
    if line.text != heading.text:
        return False
    if not _starts_page(frame, above, line):
        return False
    pairs = zip(line.cells, heading.cells, strict=True)
    lefts = [(cell.left, usual.left) for cell, usual in pairs]
    return all(frame.is_same(*pair) for pair in lefts)


def _starts_section(frame: Frame, above: Text, line: Text) -> bool:
    if not frame.is_text(line, HEADING_START, HEADING):
        return False
    return _starts_page(frame, above, line) or frame.follows(above, line, TOTAL_TO_HEADING)


def _starts_page(frame: Frame, above: Text, line: Text) -> bool:
    """Tells whether a heading is the first line of the next page."""
    is_heading = frame.has_size(line, HEADING) and frame.is_first(line)
    return is_heading and line.page == above.page + 1


def _is_in_place(frame: Frame, above: Text, line: Text) -> bool:
    """Tells whether a line follows another one of the table, or the heading, which is larger."""
    if not frame.has_size(above, HEADING):
        return frame.follows(above, line, LINE)
    distance = HEADING_TO_ROW if len(above.cells) == 1 else HEADER_TO_ROW
    return frame.follows(above, line, distance)
