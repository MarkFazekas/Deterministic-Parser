"""Finds the parts of the page before anything is read."""

from itertools import compress, count, pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.transaction_details.frame import Edges, Frame
from deterministic_parser.schemas.invoice.transaction_details.labels import AMOUNT_COLUMNS, GROSS, SECTIONS, are_known
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.design import Design
    from deterministic_parser.schemas.invoice.transaction_details.frame import Lines

    Readers = Mapping[Label, Callable[["Sheet", "Section"], None]]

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


def open_sheet(document: Document, design: Design) -> tuple[Sheet, Parts]:
    """Claims the lines of the browser, and finds the parts of the page itself."""
    browser_lines = find_browser_lines(document.pages)
    pages = list(map(browser_lines.leave_out, document.pages))
    parts = find_parts(pages, design)
    browser_lines.claim(document, left=parts.frame.left, right=parts.frame.right)
    return Sheet(document, parts.frame), parts


def find_known_sections(parts: Parts) -> Iterator[tuple[Label, Section]]:
    """Finds the known sections that stand in their order."""
    waiting = list(SECTIONS)
    for section in parts.sections:
        text = section.heading.text
        known = [label for label in waiting if label.is_known(text)]
        if known:
            waiting = waiting[waiting.index(known[0]) + 1 :]
            yield known[0], section


def read_sections(sheet: Sheet, sections: Mapping[Label, Section], readers: Readers) -> None:
    """Reads some of the sections, if the page has them."""
    for label, read_section in readers.items():
        section = sections.get(label)
        if section:
            read_section(sheet, section)


def find_parts(pages: Sequence[Text], design: Design) -> Parts:
    """Finds the parts by the gross amount at the top and by the size of the headings."""
    lines = [line for page in pages for line in page.lines]
    is_first_row = _ends_with_gross if design.fields.is_gross_last else _has_gross
    first_row = _find_first(pages[0].lines, is_first_row)
    amounts = _find_first(lines, _is_amounts_header)
    unit = first_row.cells[-1].size / design.text.size
    left = lines[0].left
    right = amounts.right + design.tables.space * unit
    table = Edges(left + design.tables.indent * unit, amounts.right)
    flow = TextFlow.between(pages, MARGINS)
    frame = Frame(left, right, unit, flow, design, table)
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
    size = frame.design.heading_size
    are_headings = [frame.is_line(line, size) for line in lines]
    headings = compress(count(), are_headings)
    for start, end in pairwise([*headings, len(lines)]):
        heading, *inside = lines[start:end]
        below = lines[end] if end < len(lines) else None
        yield Section(heading, inside, below)


def _ends_with_gross(line: Text) -> bool:
    return GROSS.is_known(line.cells[-1].text)


def _has_gross(line: Text) -> bool:
    return any(GROSS.is_known(cell.text) for cell in line.cells)


def _is_amounts_header(line: Text) -> bool:
    return are_known(line.cells, AMOUNT_COLUMNS)
