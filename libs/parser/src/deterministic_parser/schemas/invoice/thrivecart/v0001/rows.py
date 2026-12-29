"""Finds the rows of the table by the places of their lines."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import INDENT, USUAL_SIZE

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines

NOTE_SIZE = 6.6
# How far a row for a later payment is indented.
LATER_INDENT = 12
# The column of the descriptions ends here.
COLUMN_END = 329
CELL_COUNT = 2
# From the top of one line to the top of the next. The PDFs round them in steps of 0.75.
LINE = 12
TO_NOTE = 13.3
NOTE_LINE = (12, 12.75)
HEADER_TO_ROW = (26.3, 27)
LINE_TO_ROW = (27,)
LINE_TO_LATER = (26.3, 27)
NOTE_TO_ROW = (25.4, 26.2)
NOTE_TO_LATER = (24.7, 25.5)


@dataclass(slots=True, eq=False)
class Row:
    """The lines of an item or of a later payment."""

    indent: float
    names: list[Text]
    amount: Text
    notes: list[Text] = field(default_factory=list)

    @property
    def is_later(self) -> bool:
        """Tells whether this is a payment that is due later."""
        return self.indent == LATER_INDENT

    @property
    def last_line(self) -> Text:
        """The last line."""
        return (*self.names, *self.notes)[-1]


class Rows(NamedTuple):
    """The rows, and the lines from the first one on that is in none of them."""

    rows: list[Row]
    rest: Lines


def find_rows(frame: Frame, headers: Lines, lines: Lines) -> Rows:
    """Finds the rows below the headers of all pages. They end at the first line that is not in its place."""
    rows: list[Row] = []
    for place, line in enumerate(lines):
        start = _split_first_line(frame, line)
        if start and _is_next(frame, headers, rows, start):
            rows.append(start)
        elif not rows or not _add_line(frame, rows[-1], line):
            return Rows(rows, lines[place:])
    return Rows(rows, ())


def _split_first_line(frame: Frame, line: Text) -> Row | None:
    """Splits the first line of a row into the description and the amount."""
    cells = line.cells
    if len(cells) != CELL_COUNT or not frame.are_texts(cells, USUAL_SIZE):
        return None
    name, amount = cells
    if not frame.ends_at(amount, INDENT):
        return None
    for indent in (INDENT, LATER_INDENT):
        if frame.starts_at(name, indent):
            return Row(indent, [name], amount)
    return None


def _is_next(frame: Frame, headers: Lines, rows: list[Row], row: Row) -> bool:
    """Tells whether a row stands below the one before it, or below the header of the next page."""
    first = row.names[0]
    if not rows:
        is_first = frame.follows(headers[0], first, *HEADER_TO_ROW)
        return is_first and not row.is_later
    before = rows[-1]
    if first.page == before.last_line.page:
        distances = _list_distances(before, row)
        return frame.follows(before.last_line, first, *distances)
    if first.page != before.last_line.page + 1:
        return False
    return any(frame.follows(header, first, *HEADER_TO_ROW) for header in headers)


def _list_distances(before: Row, row: Row) -> tuple[float, ...]:
    if before.notes:
        return NOTE_TO_LATER if row.is_later else NOTE_TO_ROW
    return LINE_TO_LATER if row.is_later else LINE_TO_ROW


def _add_line(frame: Frame, row: Row, line: Text) -> bool:
    """Adds a line to the description or to the small print, and tells whether it belongs there."""
    if not frame.starts_at(line, row.indent):
        return False
    if frame.is_text(line, USUAL_SIZE):
        return _add_name(frame, row, line)
    # Only an item has small print.
    if row.is_later or not frame.is_text(line, NOTE_SIZE):
        return False
    return _add_note(frame, row, line)


def _add_name(frame: Frame, row: Row, line: Text) -> bool:
    is_next = not row.notes and _goes_on(frame, row, line, LINE)
    if is_next:
        row.names.append(line)
    return is_next


def _add_note(frame: Frame, row: Row, line: Text) -> bool:
    goes_on = _goes_on(frame, row, line, *NOTE_LINE)
    is_next = goes_on if row.notes else frame.follows(row.last_line, line, TO_NOTE)
    if is_next:
        row.notes.append(line)
    return is_next


def _goes_on(frame: Frame, row: Row, line: Text, *distances: float) -> bool:
    """Tells whether a line is the next one of a text, whose last line had no space for more."""
    before = row.last_line
    is_wrapped = frame.is_wrapped(before, line, COLUMN_END - row.indent)
    return is_wrapped and frame.follows(before, line, *distances)
