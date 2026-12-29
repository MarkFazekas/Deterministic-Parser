"""Finds the rows of the table, which can go on on the next pages below repeated headers."""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import COLUMNS, NAME, Row, goes_on, split_line
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.check import TABLE_RIGHT, find_header
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    LEFT,
    TINY,
    ends_at,
    follows,
    is_near,
    is_text,
    is_wrapped,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import Cells
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines

NAME_LEFT = 41.1
NAME_WIDTH = 141.4
# Where the column of the quantity ends at least. Long words elsewhere make the names narrower, and then only the place
# of a line tells that it belongs to one.
USUAL_QUANTITY = 242
# From the top of one line to the top of the next.
HEADER_TO_ROW = 20
ROW = 16.9
ROW_TO_NOTE = 16.4
NOTE_LINE = 8
NOTE_TO_ROW = 20.6
# Nothing else in the small print of the table stands at the right.
CONTINUED_LEFT = 300
CONTINUED_DISTANCES = (ROW_TO_NOTE, NOTE_TO_ROW)


class Table(NamedTuple):
    """The table on all pages, and what stands below it."""

    headers: Lines
    rows: Sequence[Row]
    # The sentences below the table on the pages before the last one.
    sentences: Lines
    # The line above the sums: a header or the last line of a row.
    above: Text
    rest: Lines


def find_table(bodies: Sequence[Text], header: Text) -> Table:
    """Finds the rows. A line that does not stand where a row or its next line must be is left out."""
    table = Table((), [], (), header, ())
    for body in bodies:
        head = header if body.page == header.page else find_repeated(body, header)
        if head is None or table.rest:
            table = table._replace(rest=(*table.rest, *body.lines))
        else:
            table = _add_page(table, head, body.within(top=head.bottom).lines)
    return table


def find_repeated(body: Text, header: Text) -> Text | None:
    """Finds the same headers with the same edges on another page."""
    found = find_header(body)
    if found is None or found.text != header.text:
        return None
    are_same = map(_have_same_edge, found.cells, header.cells, strict=True)
    return found if all(are_same) else None


def _have_same_edge(cell: Text, other: Text) -> bool:
    return is_near(cell.right, other.right)


def _add_page(table: Table, header: Text, lines: Lines) -> Table:
    end = _find_end(lines)
    rows: list[Row] = []
    inside = lines[:end]
    left_out = [line for line in inside if not _add_line(rows, header, line)]
    above = rows[-1].last if rows else header
    sentences = [line for line in left_out if _is_sentence(above, line)]
    return Table(
        headers=(*table.headers, header),
        rows=[*table.rows, *rows],
        sentences=(*table.sentences, *sentences),
        above=above,
        rest=(*table.rest, *lines[end:]),
    )


def _find_end(lines: Lines) -> int:
    """Finds the line of the sums, which is the first one at the left edge of the page."""
    are_above = takewhile(lambda line: not starts_at(line, LEFT), lines)
    return len(list(are_above))


def _add_line(rows: list[Row], header: Text, line: Text) -> bool:
    """Adds a line to the last row or as a new one, and tells whether it is either."""
    last = rows[-1] if rows else None
    if last and _is_note(last, line):
        rows[-1] = last.add_note(line)
        return True
    cells = split_line(line, header)
    if cells is None or not _is_name(cells.get(NAME)):
        return False
    is_whole = len(cells) == len(COLUMNS)
    if is_whole and _is_new_row(last, header, line):
        rows.append(Row([line], [cells]))
        return True
    if last and goes_on(last, line) and _has_full_name(last, cells, header):
        rows[-1] = last.add_line(line, cells)
        return True
    return False


def _has_full_name(row: Row, cells: Cells, header: Text) -> bool:
    """Tells whether the name of a row had no space for the text below it, which is another text otherwise."""
    name, above = cells.get(NAME), row.list_parts(NAME)
    _, quantity, *_ = header.cells
    if not name or not above or quantity.right < USUAL_QUANTITY:
        return True
    return is_wrapped(above[-1], name, NAME_WIDTH)


def _is_name(cell: Text | None) -> bool:
    return cell is None or starts_at(cell, NAME_LEFT)


def _is_new_row(last: Row | None, header: Text, line: Text) -> bool:
    if last is None:
        return follows(header, line, HEADER_TO_ROW)
    distance = NOTE_TO_ROW if last.note else ROW
    return follows(last.last, line, distance)


def _is_note(row: Row, line: Text) -> bool:
    is_small = is_text(line, TINY) and starts_at(line, NAME_LEFT)
    distance = NOTE_LINE if row.note else ROW_TO_NOTE
    return is_small and follows(row.last, line, distance)


def _is_sentence(above: Text, line: Text) -> bool:
    is_small = is_text(line, TINY) and ends_at(line, TABLE_RIGHT)
    return is_small and line.left > CONTINUED_LEFT and follows(above, line, *CONTINUED_DISTANCES)
