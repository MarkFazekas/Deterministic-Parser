"""Puts the lines of all pages together, and finds the three parts of the document."""

from dataclasses import replace
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import (
    CLOSING,
    CLOSING_START,
    END,
    Heading,
    find_heading,
)
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

# The space above and below the content of each page, in points. The lines of a browser stand in it.
MARGINS = (42, 36)


class Parts(NamedTuple):
    """The parts of the document."""

    heading: Heading
    # What is between the labels of the box and the first table.
    top: Sequence[Text]
    # What is below the header of the first table.
    tables: Sequence[Text]
    closing: Sequence[Text]


def split_document(document: Document) -> Parts:
    """Finds the parts. What a browser has added is not in them."""
    browser_lines = find_browser_lines(document.pages)
    pages = [browser_lines.leave_out(page) for page in document.pages]
    heading = find_heading(pages[0])
    if heading is None:
        message = "The first page does not start with the title and the table"
        raise SchemaError(message)
    frame = replace(heading.frame, flow=TextFlow.between(pages, MARGINS))
    heading = heading._replace(frame=frame)
    left, right = map(frame.place, (CLOSING_START, END))
    browser_lines.claim(document, left=left, right=right)
    return _split(heading, [line for page in pages for line in page.lines])


def _split(heading: Heading, lines: Sequence[Text]) -> Parts:
    top = lines.index(heading.labels) + 1
    header = lines.index(heading.header)
    below = lines[header + 1 :]
    closing = _find_closing(heading, below)
    return Parts(
        heading,
        top=lines[top:header],
        tables=below[:closing],
        closing=below[closing:],
    )


def _find_closing(heading: Heading, lines: Sequence[Text]) -> int:
    """Returns the place of the first line that is as large as the closing text and starts where it does."""
    for place, line in enumerate(lines):
        if heading.frame.is_text(line, CLOSING_START, CLOSING):
            return place
    return len(lines)
