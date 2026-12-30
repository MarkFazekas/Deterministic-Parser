"""Finds the rows of the table by the geometry of the layout.

Every cell is centred in its row: the numbers beside a name of two lines stand between its lines. So the place of the
number of a row says how many lines its name has, and with that where each of them must be. Only a name has several
lines: a second one in another cell could be a stray number, so such a row is not certain.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import is_block, is_near, is_text, is_text_from, is_text_to
from deterministic_parser.schemas.invoice.billingo.v0001.frame import ITALIC, LINE, SMALL, USUAL

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines

    type Cells = Mapping[str, Lines]

NAME = "name"
QUANTITY = "quantity"
UNIT_PRICE = "unit_price"
NET = "net"
RATE = "vat_rate"
GROSS = "gross"
COLUMNS = (NAME, QUANTITY, UNIT_PRICE, NET, RATE, GROSS)
TABLE_RIGHT = 553.4
# The column of the row numbers grows with them, and moves the names.
NAME_LEFT = 61.8
WIDEST_NAME_LEFT = 72
INDEX_LEFT = 41.4
NOTE_LEFT = 63
# From the top of one line to the top of the next.
HEADER_TO_ROW = 24.8
ROW = 26.4
ROW_TO_NOTE = 12.5
NOTE_LINE = 10.8
NOTE_TO_ROW = 24.8
HALF_LINE = 6
TOLERANCE = 1.3
# A number with a unit at the end of a line.
QUANTITY_AT_END = r"(?<!\S)-?[0-9][0-9 ]*(?:,[0-9]+)?\s[^\s0-9]\S*$"
# The least space between two columns is 10.4, and a usual one between two words is less than 3.
COLUMN_GAP = 6
# A line belongs to a row if its middle is between these edges, from the top of the first and of the last line.
ROOM_ABOVE = -1
ROOM_BELOW = 11.5


class Row(NamedTuple):
    """The cells of a row, each with its lines, and the small print below it."""

    number: Text
    cells: Cells
    note: Lines
    # Where the first line of the next row must be if that has only one.
    end: float

    def get_text(self, name: str) -> str:
        """Returns the text of a cell with a number."""
        return self.cells[name][0].text


class PageRows(NamedTuple):
    """The rows below one header."""

    header: Text
    rows: Sequence[Row]

    @property
    def end(self) -> float:
        """Where the next row would be."""
        if self.rows:
            return self.rows[-1].end
        return self.header.top + HEADER_TO_ROW


def find_header(body: Text) -> Text | None:
    """Finds the line with the headers of the table."""
    return next(filter(_is_header, body.lines), None)


def has_same_columns(header: Text, other: Text) -> bool:
    """Tells whether a header repeats another one, at the same places."""
    if header.text != other.text:
        return False
    edges = [cell.right for cell in header.cells]
    repeated = [cell.right for cell in other.cells]
    return all(map(is_near, edges, repeated, strict=True))


def find_rows(body: Text, header: Text, count: int) -> PageRows:
    """Finds the rows of a page until one is not certain, after a number of rows on the pages before."""
    below = body.within(top=header.bottom)
    notes = [line for line in below.lines if is_text_from(line, NOTE_LEFT, ITALIC)]
    numbers = [cell for cell in below.cells if is_text_from(cell, INDEX_LEFT, USUAL)]
    found = PageRows(header, [])
    for expected, number in enumerate(numbers, start=count + 1):
        if number.text != str(expected):
            break
        row = _take_row(below, header, number, found.end)
        if row is None:
            break
        found = PageRows(header, [*found.rows, _add_note(row, notes)])
    return found


def _is_header(line: Text) -> bool:
    cells = line.cells
    is_left = NAME_LEFT - TOLERANCE < line.left < WIDEST_NAME_LEFT
    if len(cells) != len(COLUMNS) or not is_left:
        return False
    are_small = all(is_text(cell, SMALL) for cell in cells)
    return are_small and is_near(line.right, TABLE_RIGHT)


def _take_row(below: Text, header: Text, number: Text, start: float) -> Row | None:
    """Takes the row around its number, if every line of it is where it must be."""
    half_lines = round((number.top - start) / HALF_LINE)
    height = half_lines * HALF_LINE
    is_in_place = is_near(number.top, start + height, TOLERANCE)
    if half_lines < 0 or not is_in_place:
        return None
    top, bottom = number.top - height, number.top + height
    region = below.within(top=top + ROOM_ABOVE, bottom=bottom + ROOM_BELOW)
    cells = _split_cells(region, header, number)
    if cells is None or not _is_centred(cells, number, half_lines + 1):
        return None
    return Row(number, cells, (), bottom + ROW)


def _add_note(row: Row, notes: Lines) -> Row:
    """Adds the small print that stands directly below a row."""
    lines: list[Text] = []
    top = row.end - ROW + ROW_TO_NOTE
    for line in notes:
        if is_near(line.top, top, TOLERANCE):
            lines.append(line)
            top = line.top + NOTE_LINE
    if not lines:
        return row
    end = lines[-1].top + NOTE_TO_ROW
    return row._replace(note=lines, end=end)


def _is_centred(cells: Cells, number: Text, count: int) -> bool:
    """Tells whether the lines of the name stand around the middle of the row, and every other cell in it."""
    names, *others = cells.values()
    if len(names) != count or not is_block(names, LINE):
        return False
    first = names[0]
    top = number.top - HALF_LINE * (count - 1)
    are_beside = all(_is_beside(lines, number) for lines in others)
    return are_beside and is_near(first.top, top, TOLERANCE)


def _is_beside(lines: Lines, number: Text) -> bool:
    """Tells whether a cell has a single line, beside the number of the row."""
    if len(lines) != 1:
        return False
    line = lines[0]
    return is_near(line.top, number.top, TOLERANCE)


def _split_cells(region: Text, header: Text, number: Text) -> Cells | None:
    """Cuts a row at the right edges of its columns. If a text crosses one of them, nothing is certain."""
    edges = [cell.right for cell in header.cells[1:]]
    parts = list(region.cut_before(header.left))
    if parts[0] != number:
        return None
    for edge in edges:
        parts.extend(parts.pop().cut_after(edge))
    parts.pop()
    # A text that crosses an edge is in none of the parts.
    kept = [index for part in parts for index in part.indexes]
    if len(kept) != len(region.indexes):
        return None
    names, quantities = _split_name(parts[1], edges[0])
    if not all(is_text_from(name, header.left, USUAL) for name in names):
        return None
    numbers = [quantities, *(part.lines for part in parts[2:])]
    if not all(map(_are_aligned, numbers, edges, strict=True)):
        return None
    return dict(zip(COLUMNS, [names, *numbers], strict=True))


def _are_aligned(lines: Lines, edge: float) -> bool:
    return all(is_text_to(line, edge, USUAL) for line in lines)


def _split_name(both: Text, edge: float) -> tuple[Lines, Lines]:
    """Splits the lines of the name from those of the quantity, which end at the edge."""
    names: list[Text] = []
    quantities: list[Text] = []
    for line in both.lines:
        name = line
        if is_near(line.right, edge):
            quantity = _find_quantity(line.cells[-1])
            quantities.append(quantity)
            name = line.leave_out(quantity)
        if name:
            names.append(name)
    return names, quantities


def _find_quantity(last: Text) -> Text:
    """Finds the quantity in the last part of a line, to which a long name can come so near that they seem to be one."""
    quantity = last.search(QUANTITY_AT_END)
    if quantity is None:
        return last
    name = last.leave_out(quantity)
    is_apart = quantity.left - name.right > COLUMN_GAP if name else True
    return quantity if is_apart else last
