"""Finds the parts of the page before anything is read."""

from itertools import compress, count, pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import (
    HEADING_SIZE,
    SMALL_SIZE,
    Frame,
)
from deterministic_parser.schemas.invoice.transaction_details.v0001.labels import AMOUNT_COLUMNS, GROSS, are_known
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Lines

# The space above and below the content of each page, in points.
MARGINS = (28, 28)


class Sheet(NamedTuple):
    """What every reader needs: the document, and the places in it."""

    document: Document
    frame: Frame


class Section(NamedTuple):
    """A heading, the lines up to the next heading, and that heading."""

    heading: Text
    lines: Lines
    below: Text | None


class Parts(NamedTuple):
    """The parts of the page from top to bottom."""

    frame: Frame
    # Such as "Transaction details".
    page_title: Text
    # Such as "Payment sent to Sample Ltd".
    title: Lines
    # The first line has the labels of the first row, which ends with the gross amount.
    fields: Lines
    sections: Sequence[Section]


def find_parts(pages: Sequence[Text]) -> Parts:
    """Finds the parts by the gross amount at the top and by the size of the headings."""
    lines = [line for page in pages for line in page.lines]
    first_row = _find_first(pages[0].lines, _ends_with_gross)
    amounts = _find_first(lines, _is_amounts_header)
    unit = first_row.cells[-1].size / SMALL_SIZE
    flow = TextFlow.between(pages, MARGINS)
    frame = Frame(lines[0].left, amounts.right, unit, flow)
    return _split(frame, lines, first_row)


def _split(frame: Frame, lines: Lines, first_row: Text) -> Parts:
    (page_title, *title), below = _split_before(lines, first_row)
    sections = list(_find_sections(frame, below))
    fields = below
    if sections:
        fields, _ = _split_before(below, sections[0].heading)
    return Parts(frame, page_title, title, fields, sections)


def _find_first(lines: Lines, is_wanted: Callable[[Text], bool]) -> Text:
    found = next(filter(is_wanted, lines), None)
    if found is None:
        message = "The page does not have the gross amount at the top or no table with the details of the amount"
        raise SchemaError(message)
    return found


def _split_before(lines: Lines, line: Text) -> tuple[Lines, Lines]:
    place = lines.index(line)
    return lines[:place], lines[place:]


def _find_sections(frame: Frame, lines: Lines) -> Iterator[Section]:
    """Splits the lines at the headings."""
    are_headings = [frame.is_line(line, HEADING_SIZE) for line in lines]
    headings = compress(count(), are_headings)
    for start, end in pairwise([*headings, len(lines)]):
        heading, *inside = lines[start:end]
        below = lines[end] if end < len(lines) else None
        yield Section(heading, inside, below)


def _ends_with_gross(line: Text) -> bool:
    return GROSS.is_known(line.cells[-1].text)


def _is_amounts_header(line: Text) -> bool:
    return are_known(line.cells, AMOUNT_COLUMNS)
