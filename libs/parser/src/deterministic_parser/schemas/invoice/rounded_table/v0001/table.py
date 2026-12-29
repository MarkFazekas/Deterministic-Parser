"""Finds the rows of the table, which can go on on the next pages below a repeated header."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Columns
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import follows, is_near, is_text, start_at
from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import TOTAL_WITHOUT_VAT

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import Lines

AMOUNTS = ("unit_price", "tax", "total")
NAMES = ("description", "quantity", *AMOUNTS)
# From the top of one line to the top of the next.
HEADER_TO_ROW = 28.4
LINE = 13.65
ROW_TO_ROW = 26.6
# The last row has a height of its own. It grows only if it has more than three lines.
LAST_ROW_TO_TOTALS = 66.7
LONG_ROW_TO_TOTALS = 27
HEADER_TO_TOTALS = 29.2
# On the next page.
HEADER_TOP = 47.4
# From the left edge of the quantity.
TOTALS_INDENT = 7.5
TOTALS_COUNT = 3


class Row(NamedTuple):
    """The lines of an item, cut into columns."""

    lines: list[Text]
    cells: list[Mapping[str, Text]]

    def list_parts(self, name: str) -> Lines:
        """Lists the texts of a column, or none if they do not follow each other from the first line on."""
        parts = [cells[name] for cells in self.cells]
        filled = list(filter(None, parts))
        return filled if filled == parts[: len(filled)] else []

    def print_parts(self, name: str) -> str:
        """Returns the text of a column."""
        return "\n".join(part.text for part in self.list_parts(name))


class Table(NamedTuple):
    """The table with its totals, and the lines below them."""

    headers: list[Text]
    rows: list[Row]
    totals: Lines
    rest: Lines

    def list_amounts(self) -> Iterator[str]:
        """Lists the amounts of the items as they are printed."""
        for row in self.rows:
            yield from map(row.print_parts, AMOUNTS)


def find_table(document: Document, header: Text) -> Table:
    """Finds all parts of the table."""
    table = Table([], [], (), ())
    for page in document.pages:
        head = header if page.page == header.page else _find_repeated(page, header)
        if head is None:
            continue
        table.headers.append(head)
        lines = page.within(top=head.bottom).lines
        end = _find_totals(header, lines)
        table.rows.extend(_find_rows(head, lines[:end]))
        if end is not None:
            return _add_totals(document, table, lines[end:])
    return table


def _add_totals(document: Document, table: Table, lines: Lines) -> Table:
    """Adds the totals, if they stand where they must be, and everything below them."""
    first = lines[0]
    pages = document.pages[first.page :]
    later = [line for page in pages for line in page.lines]
    above = _find_above(table)
    rest = (*lines[TOTALS_COUNT:], *later)
    if above is None or not _is_below(above, first):
        return table._replace(rest=rest)
    return table._replace(totals=lines[:TOTALS_COUNT], rest=rest)


def _find_repeated(page: Text, header: Text) -> Text | None:
    """Finds the same headers at the top of a page."""
    first = next(iter(page.lines), header)
    is_at_the_top = is_near(first.top, HEADER_TOP)
    if not is_at_the_top or first.text != header.text:
        return None
    pairs = zip(first.cells, header.cells, strict=False)
    are_same = [start_at([cell], other.left) for cell, other in pairs]
    return first if all(are_same) else None


def _find_totals(header: Text, lines: Lines) -> int | None:
    """Finds the first line of the totals by its label and its place."""
    edge = header.cells[1].left + TOTALS_INDENT
    for place, line in enumerate(lines):
        label = line.cells[0]
        is_in_place = is_text(label) and start_at([label], edge)
        if is_in_place and TOTAL_WITHOUT_VAT.is_known(label.text):
            return place
    return None


def _find_rows(header: Text, lines: Lines) -> list[Row]:
    """Puts the lines of a page together. A line that is not where a row or its next line must be is left out."""
    columns = Columns(header, *NAMES)
    rows: list[Row] = []
    distance = HEADER_TO_ROW
    for before, line in pairwise((header, *lines)):
        cells = columns.split(line)
        if all(cells.values()) and follows(before, line, distance):
            rows.append(Row([line], [cells]))
        elif rows and follows(before, line, LINE):
            rows[-1].lines.append(line)
            rows[-1].cells.append(cells)
        distance = ROW_TO_ROW
    return rows


def _find_above(table: Table) -> Row | Text | None:
    """Finds what must stand above the totals on their page: a row, or the header of a table without any."""
    header = table.headers[-1]
    if not table.rows:
        return header if len(table.headers) == 1 else None
    last = table.rows[-1]
    return last if last.lines[0].page == header.page else None


def _is_below(above: Row | Text, totals: Text) -> bool:
    if not isinstance(above, Row):
        return follows(above, totals, HEADER_TO_TOTALS)
    long_row = LONG_ROW_TO_TOTALS + LINE * (len(above.lines) - 1)
    return follows(above.lines[0], totals, max(LAST_ROW_TO_TOTALS, long_row))
