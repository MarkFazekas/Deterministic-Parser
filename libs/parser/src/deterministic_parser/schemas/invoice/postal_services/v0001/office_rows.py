"""Finds out what each line in the two tables of the post offices is, by its columns and the forms of its texts."""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    LEFT,
    ROW,
    WRAPPED_ROW,
    follows,
    make_columns,
    split_row,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.values import (
    parse_date,
    parse_name,
    parse_number,
    parse_words,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.frame import Cells

    type Forms = Mapping[str, Callable[[str], object | None]]

# From the last line of a header to the first row. The browser moves the row to a whole pixel, up or down.
FIRST_ROW = 13.5

AGREEMENT = "agreement_number"
NAME = "name"
DAY = "day"
NET = "net"
OFFICE_COLUMNS = make_columns(
    left={AGREEMENT: LEFT, NAME: 79.2, "period_start": 165.6, "period_end": 230.4},
    right={NET: 360, "gross": 424.8, "reduced_net": 489.6, "reduced_gross": 554.4},
)
OFFICE_FORMS: Forms = MappingProxyType(
    {
        NAME: parse_name,
        "period_start": parse_date,
        "period_end": parse_date,
        NET: parse_number,
        "gross": parse_number,
        "reduced_net": parse_number,
        "reduced_gross": parse_number,
    }
)
# No document has a value in the two columns of the buyer, so nobody knows their form, and a text there stays a leftover.
OWN_CODE = "own_code"
OWN_NAME = "own_name"
DAY_COLUMNS = make_columns(
    left={AGREEMENT: LEFT, NAME: 64.8, OWN_CODE: 165.6, OWN_NAME: 223.2, DAY: 324},
    right={NET: 439.2},
)
DAY_FORMS: Forms = MappingProxyType({DAY: parse_date, NET: parse_number})
TOTAL_FORMS: Forms = MappingProxyType({AGREEMENT: parse_words, NET: parse_number})
KNOWN_COLUMNS = frozenset((AGREEMENT, NAME, DAY, NET))
# Each line of a table becomes a letter: the first one of a post office, more of its name, its next day, and the total.
START = "s"
MORE = "m"
NEXT_DAY = "d"
TOTAL = "t"
UNKNOWN = "?"
POST_OFFICE = re.compile("sm*d*")


class Row(NamedTuple):
    """A line of a table, with its letter and its cells."""

    kind: str
    cells: Cells
    line: Text


def make_office_row(line: Text) -> Row:
    """Finds out what a line of the first table is."""
    cells = split_row(line, OFFICE_COLUMNS)
    return Row(_classify_office(cells), cells, line)


def make_day_row(line: Text) -> Row:
    """Finds out what a line of the second table is."""
    cells = split_row(line, DAY_COLUMNS)
    return Row(_classify_day(cells), cells, line)


def _classify_office(cells: Cells) -> str:
    if cells.keys() == {NAME}:
        return MORE
    return START if _has(cells, OFFICE_FORMS) else UNKNOWN


def _classify_day(cells: Cells) -> str:
    if cells.keys() == {NAME}:
        return MORE
    if cells.keys() == {AGREEMENT, NET}:
        is_total = _has(cells, TOTAL_FORMS)
        return TOTAL if is_total else UNKNOWN
    if not _has(cells, DAY_FORMS) or not cells.keys() <= KNOWN_COLUMNS:
        return UNKNOWN
    if NAME in cells:
        return START
    return UNKNOWN if AGREEMENT in cells else NEXT_DAY


def group_rows(before: Text, rows: Sequence[Row]) -> Sequence[Sequence[Row]]:
    """Puts the lines of each post office together, or returns nothing if a line is missing between two others.

    The line before the first one is the last one of the header.
    """
    distance = FIRST_ROW
    for row in rows:
        if not _can_follow(before, row, distance):
            return ()
        before = row.line
        distance = ROW
    letters = "".join(line.kind for line in rows)
    places = [match.span() for match in POST_OFFICE.finditer(letters)]
    return [rows[start:end] for start, end in places]


def _can_follow(before: Text, row: Row, distance: float) -> bool:
    """Tells whether a line is at the right distance. A name does not go on at the next page."""
    if row.kind == MORE:
        return follows(before, row.line, WRAPPED_ROW)
    is_moved = row.line.page == before.page + 1
    return is_moved or follows(before, row.line, distance)


def list_names(group: Sequence[Row]) -> Sequence[Text]:
    """Lists the lines of the name."""
    names = (row.cells.get(NAME) for row in group)
    return [name for name in names if name]


def _has(cells: Cells, forms: Forms) -> bool:
    """Tells whether a row has all the values that it always has, each in its form."""
    if not cells.keys() >= forms.keys():
        return False
    printed = [cells[name].text for name in forms]
    pairs = zip(forms.values(), printed, strict=True)
    parsed = [parse(text) for parse, text in pairs]
    return None not in parsed
