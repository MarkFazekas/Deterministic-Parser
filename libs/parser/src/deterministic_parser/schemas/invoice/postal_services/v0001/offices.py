"""Finds the two tables of the post offices, which start a new page below the totals.

The first one has a row for each post office. The second one has a row for each day, and only the first row of a post office
has its name. A long name goes on at the next line in both.
"""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    HEAD_LINE,
    LEFT,
    ROW,
    SAME_TOP,
    TABLE,
    follows,
    is_near,
    is_run,
    starts_at,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.headers import (
    Header,
    is_same,
    join_header,
    split_header,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.office_rows import (
    AGREEMENT,
    DAY_COLUMNS,
    MORE,
    OFFICE_COLUMNS,
    TOTAL,
    UNKNOWN,
    group_rows,
    list_names,
    make_day_row,
    make_office_row,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.frame import Cells, Columns
    from deterministic_parser.schemas.invoice.postal_services.v0001.office_rows import Row

    type Lines = Sequence[Text]

# The top of the first title on its page.
TITLE_TOP = 138
# The lines of a header: the title of the table is above it.
HEADER_LINES = 2
# From the last row of the first table to the title of the second one.
TO_TITLE = 26


class OfficeRow(NamedTuple):
    """A row of the first table, with all lines of the name."""

    cells: Cells
    name: Sequence[Text]


class DetailRow(NamedTuple):
    """A post office of the second table, with all lines of the name and its days."""

    agreement: Text | None
    name: Sequence[Text]
    days: Sequence[Cells]


class OfficeTable(NamedTuple):
    """The first table. The rows are all that stands in it if `are_all`."""

    title: Text
    header: Header
    rows: Sequence[OfficeRow]
    are_all: bool


class DetailTable(NamedTuple):
    """The second table with its total."""

    title: Text
    header: Header
    rows: Sequence[DetailRow]
    total: Cells
    are_all: bool


class Found(NamedTuple):
    """The title and the header of a table, and the lines below them."""

    title: Text
    header: Header
    lines: Sequence[Text]


class Offices(NamedTuple):
    """Both tables, and the lines below them."""

    offices: OfficeTable | None
    details: DetailTable | None
    rest: Sequence[Text]


def find_offices(lines: Sequence[Text], pages: Sequence[Text]) -> Offices:
    """Finds the tables at the start of the lines below the totals."""
    if not lines or not is_near(lines[0].top, TITLE_TOP, SAME_TOP):
        return Offices(None, None, lines)
    first = _find_header(lines, OFFICE_COLUMNS, pages)
    if first is None:
        return Offices(None, None, lines)
    offices, below = _find_office_rows(first)
    second = _find_header(below, DAY_COLUMNS, pages)
    if second is None:
        return Offices(offices, None, below)
    details, rest = _find_detail_rows(second)
    return Offices(offices, details, rest)


def _find_header(lines: Sequence[Text], columns: Columns, pages: Sequence[Text]) -> Found | None:
    """Finds a title with a header below it, and takes the same header out of the next pages."""
    if not _has_header(lines, columns):
        return None
    title, *header = lines[: HEADER_LINES + 1]
    first, second = (split_header(line, columns) for line in header)
    cells = join_header(pages[title.page - 1], first, second)
    rows, repeated = _split_repeated(lines[len(header) :], header)
    return Found(title, Header(header, cells, repeated), rows)


def _has_header(lines: Sequence[Text], columns: Columns) -> bool:
    """Tells whether there are a title and the two lines of a header, of which the first has all columns."""
    if len(lines) <= HEADER_LINES:
        return False
    title, *header = lines[: HEADER_LINES + 1]
    if not starts_at(title, LEFT, TABLE):
        return False
    first, second = (split_header(line, columns) for line in header)
    is_even = follows(title, header[0], ROW)
    if not is_even or not is_run(header, HEAD_LINE):
        return False
    return bool(second) and first.keys() == columns.keys()


def _split_repeated(lines: Lines, header: Lines) -> tuple[Lines, Lines]:
    """Separates the rows from the headers at the top of the next pages. The first line is the end of the header."""
    rows: list[Text] = []
    repeated: list[Text] = []
    for index, line in enumerate(lines[1:], start=1):
        is_at_top = line.page > lines[index - 1].page
        if is_at_top and is_same(lines[index:], header):
            repeated += lines[index : index + HEADER_LINES]
        if line not in repeated:
            rows.append(line)
    return rows, repeated


def _find_office_rows(found: Found) -> tuple[OfficeTable, Sequence[Text]]:
    """Takes the rows up to the title of the second table, which is the first line without the right cells."""
    everything = map(make_office_row, found.lines)
    rows = list(takewhile(lambda row: row.kind != UNKNOWN, everything))
    groups = group_rows(found.header.lines[-1], rows)
    offices = list(map(_make_office, groups))
    are_all = _count(groups) == len(rows)
    table = OfficeTable(found.title, found.header, offices, are_all)
    rest = found.lines[len(rows) :]
    before = [found.header.lines[-1]]
    before += found.lines[: len(rows)]
    # Below a gap that is too large, a row can be missing.
    return table, rest if _is_title(before[-1], rest) else ()


def _make_office(group: Sequence[Row]) -> OfficeRow:
    first = group[0]
    return OfficeRow(first.cells, list_names(group))


def _count(groups: Sequence[Sequence[Row]]) -> int:
    return sum(map(len, groups))


def _is_title(before: Text, lines: Sequence[Text]) -> bool:
    """Tells whether the title of the second table can be next: below a gap, or at the top of the next page."""
    if not lines:
        return False
    is_moved = lines[0].page == before.page + 1
    return is_moved or follows(before, lines[0], TO_TITLE)


def _find_detail_rows(found: Found) -> tuple[DetailTable, Sequence[Text]]:
    """Takes the rows up to the total."""
    everything = list(map(make_day_row, found.lines))
    rows = list(takewhile(lambda row: row.kind != TOTAL, everything))
    end = everything[len(rows) :]
    total = end[0].cells if end else {}
    # The distance of the total counts too.
    lines = everything[: len(rows) + 1] if end else ()
    groups = group_rows(found.header.lines[-1], lines)
    details = list(map(_make_details, groups))
    are_all = _count(groups) == len(rows)
    table = DetailTable(found.title, found.header, details, total, are_all)
    return table, found.lines[len(rows) + 1 :]


def _make_details(group: Sequence[Row]) -> DetailRow:
    days = [row.cells for row in group if row.kind != MORE]
    return DetailRow(days[0].get(AGREEMENT), list_names(group), days)
