"""Finds the rows below the header of the table."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.frame import (
    CONTACT,
    SAME_EDGE,
    SMALL,
    USUAL,
    ends_at,
    is_between,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.libristo.v0001.values import parse_code

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

    type Limits = tuple[float, float]

# The right edges of the rate and of the two amounts.
RIGHTS = (421.8, 482.8, 543.8)
QUANTITY_MIDDLE = 381.8
SAME_MIDDLE = 1
QUANTITY_RIGHT = 400
# The empty first column of an order is narrower.
NAME_LEFTS = (122.7, 112.5)
# Where the longest line of a description ends.
NAME_RIGHT = 361.5
# A line breaks when the next word would end behind this place.
SHORTEST_LINE = 358.5
# From the first line of the header to the others.
TO_MIDDLE = (2.5, 4.3)
TO_LOWER = (5.5, 7.3)

# The first line of a description stands behind a picture, whose width differs.
ITEM_OFFSETS = (12.8, 10.9)
SAME_OFFSET = 0.5
# From the bottom of one line to the bottom of the next.
NEXT_LINE = (7.2, 9.9)
NEXT_ROW = (12.8, 17.5)
TO_LAST_ROWS = (25, 31.5)


class Header(NamedTuple):
    """The labels of the columns, from left to right."""

    name: Text
    quantity: Text
    rate: Text
    # Both have the same label.
    first_amount: Text
    amount: Text

    @property
    def bottom(self) -> float:
        """The end of the lowest line."""
        return max(label.bottom for label in self)


class Cells(NamedTuple):
    """The numbers of a row, from left to right."""

    quantity: Text
    rate: Text
    first_amount: Text
    amount: Text


class Row(NamedTuple):
    """An item or one of the last rows."""

    names: Sequence[Text]
    cells: Cells
    # From the left edge of the column to the first line.
    offset: float
    # Whether there is no row above it on its page, and whether it stands apart from the one above it.
    is_first: bool
    is_apart: bool
    code: Text | None = None


class Rows(NamedTuple):
    """The rows of all pages."""

    headers: Sequence[Header]
    rows: Sequence[Row]
    # Whether a line of the table is in none of them. It may be a row too, and then the sums say nothing.
    has_unread_line: bool


def find_header(page: Text) -> Header | None:
    """Finds the header, in which the labels of the numbers have two lines and stand higher than the others."""
    small = [cell for cell in page.cells if is_text(cell, SMALL)]
    for cell in small:
        if ends_at(cell, RIGHTS[0], SMALL):
            header = _complete_header(page, small, cell.top)
            if header:
                return header
    return None


def _complete_header(page: Text, small: Sequence[Text], top: float) -> Header | None:
    uppers = _find_numbers(small, top, (-1, 1))
    lowers = _find_numbers(small, top, TO_LOWER)
    middles = [cell for cell in small if is_between(cell.top - top, TO_MIDDLE)]
    names = list(filter(_is_name, middles))
    quantities = [cell for cell in middles if _is_quantity(cell, SMALL)]
    if None in uppers or None in lowers or not names or not quantities:
        return None
    pairs = zip(uppers, lowers, strict=True)
    labels = [page.pick(filter(None, pair)) for pair in pairs]
    return Header(names[0], quantities[0], *labels)


def _is_name(cell: Text) -> bool:
    return any(starts_at(cell, left, SMALL) for left in NAME_LEFTS)


def _find_numbers(small: Iterable[Text], top: float, distances: Limits) -> Sequence[Text | None]:
    line = [cell for cell in small if is_between(cell.top - top, distances)]
    return [_find_at(line, right) for right in RIGHTS]


def _find_at(line: Iterable[Text], right: float) -> Text | None:
    return next((cell for cell in line if ends_at(cell, right, SMALL)), None)


def _is_quantity(cell: Text, size: float) -> bool:
    if not is_text(cell, size):
        return False
    distance = (cell.left + cell.right) / 2 - QUANTITY_MIDDLE
    return abs(distance) <= SAME_MIDDLE


def find_rows(regions: Iterable[tuple[Text, Header | None]]) -> Rows:
    """Finds the rows below each header. Without one, all lines stay leftovers."""
    headers: list[Header] = []
    rows: list[Row] = []
    unread = 0
    for region, header in regions:
        unread += len(region.lines)
        if header is None:
            continue
        headers.append(header)
        for row in _find_page_rows(region.lines, header.name.left):
            unread -= len(row.names)
            rows.append(row)
    kept = list(filter(None, map(_split_code, rows)))
    has_lost_row = len(kept) != len(rows)
    return Rows(headers, kept, unread > 0 or has_lost_row)


def _find_page_rows(lines: Sequence[Text], left: float) -> Sequence[Row]:
    rows: list[Row] = []
    for line in lines:
        above = rows[-1].names[-1] if rows else None
        row = _start_row(above, line, left)
        if row:
            rows.append(row)
        elif above and _goes_on(above, line, left):
            last = rows.pop()
            rows.append(last._replace(names=(*last.names, line)))
    return rows


def _start_row(above: Text | None, line: Text, left: float) -> Row | None:
    """Makes a row, or nothing if it stands at no usual distance from the one above it."""
    name, numbers = line.cut_after(NAME_RIGHT)
    cells = _split_numbers(numbers)
    if not name or cells is None:
        return None
    distance = name.bottom - above.bottom if above else 0
    is_apart = is_between(distance, TO_LAST_ROWS)
    if above and not is_apart and not is_between(distance, NEXT_ROW):
        return None
    offset = name.left - left
    return Row((name,), cells, offset, is_first=above is None, is_apart=is_apart)


def _split_numbers(numbers: Text) -> Cells | None:
    """Splits the numbers of a row, of which large ones nearly touch each other."""
    quantity, rest = numbers.cut_after(QUANTITY_RIGHT)
    parts = []
    for right in RIGHTS:
        part, rest = rest.cut_after(right)
        parts.append(part)
    are_at_place = all(map(ends_at, parts, RIGHTS, strict=True))
    if rest or not are_at_place or not _is_quantity(quantity, USUAL):
        return None
    return Cells(quantity, *parts)


def _goes_on(above: Text, line: Text, left: float) -> bool:
    """Tells whether a description goes on, which it does only if the first word had no space above.

    Nothing follows a code, which ends with larger signs.
    """
    word = line.search(r"^\S+")
    is_at_edge = abs(line.left - left) <= SAME_EDGE
    if word is None or len(line.cells) > 1:
        return False
    distance = line.bottom - above.bottom
    if not is_at_edge or not is_text(above) or not is_between(distance, NEXT_LINE):
        return False
    width = word.right - word.left
    return above.right + width > SHORTEST_LINE and line.right <= NAME_RIGHT


def _split_code(row: Row) -> Row | None:
    """Takes the code from the end of a description, and returns nothing if it is not certain where it starts.

    The layout prints the last three signs of a code larger than everything before them. Without them the last word is a
    part of the description.
    """
    *others, last = row.names
    if not all(map(is_text, others)):
        return None
    if is_text(last):
        return row
    end = last.search(r"\S{1,3}$")
    start = last.leave_out(end) if end else None
    if not is_text(end, CONTACT) or not is_text(start):
        return None
    code = last.search(r"\S+$")
    if code is None or len(last.cells) > 1:
        return None
    return _take_code(row, code) if parse_code(code.text) else None


def _take_code(row: Row, code: Text) -> Row | None:
    """Takes a code from the last line, which can hold nothing else. Then it must be whole.

    A line can break behind a hyphen, so such a code can have started in the line above.
    """
    *others, last = row.names
    name = last.leave_out(code)
    if name:
        return row._replace(names=[*others, name], code=code)
    is_whole = others and not others[-1].search("-$")
    return row._replace(names=others, code=code) if is_whole else None
