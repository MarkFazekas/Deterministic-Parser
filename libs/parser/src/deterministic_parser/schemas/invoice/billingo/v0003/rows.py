"""Finds the rows of the table by the geometry of the layout.

A row has no number of its own, but a gross price at the right edge of the table. Every cell is centred in its row: the
numbers beside a name of two lines stand between its lines. So the place of the gross price says how many lines the name
has, and with that where each of them must be. Only a name has several lines: a second one in another cell could be a
stray number, so such a row is not certain.
"""

from collections import defaultdict
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import is_block, is_near, is_text, is_text_from
from deterministic_parser.schemas.invoice.billingo.v0003.frame import LEFT, LINE, ROW_SIZE, SMALL, TINY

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
TABLE_RIGHT = 556.4
SIZE_TOLERANCE = 0.1
# A number can end a little before its header.
EDGE_TOLERANCE = 1.5
# From the top of one line to the top of the next.
HEADER_TO_ROW = 22.7
ROW = 25.8
ROW_TO_NOTE = 12.5
NOTE_LINE = 10.8
NOTE_TO_ROW = 25.3
HALF_LINE = 6
TOLERANCE = 1.3
# The space between two rows differs a little more than that between two lines.
ROW_TOLERANCE = 1.6
# A line belongs to a row if its middle is between these edges, from the top of the first and of the last line.
ROOM_ABOVE = -1
ROOM_BELOW = 11.5


class Row(NamedTuple):
    """The cells of a row, each with its lines, and the small print below it."""

    cells: Cells
    note: Lines
    # Where the first line of the next row must be if that has only one.
    end: float

    def get_text(self, name: str) -> str:
        """Returns the text of a cell with a number."""
        return self.cells[name][0].text

    def count_cells(self) -> int:
        """Counts the lines of all cells."""
        return sum(map(len, self.cells.values()))


class PageRows(NamedTuple):
    """The rows below one header."""

    header: Text
    rows: Sequence[Row]
    # Whether no other text in the size of the rows is there. Otherwise a row is missing, so no sum says anything.
    is_whole: bool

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


def find_rows(body: Text, header: Text) -> PageRows:
    """Finds the rows of a page until one is not certain."""
    below = body.within(top=header.bottom)
    notes = [line for line in below.lines if is_text_from(line, LEFT, SMALL)]
    texts = [cell for cell in below.cells if is_near(cell.size, ROW_SIZE, SIZE_TOLERANCE)]
    prices = [cell for cell in texts if is_near(cell.right, header.right, EDGE_TOLERANCE)]
    rows: list[Row] = []
    for price in prices:
        start = PageRows(header, rows, is_whole=True).end
        row = _take_row(below, header, price, start)
        if row is None:
            break
        rows.append(_add_note(row, notes))
    count = sum(row.count_cells() for row in rows)
    return PageRows(header, rows, is_whole=count == len(texts))


def _is_header(line: Text) -> bool:
    is_in_place = is_near(line.left, LEFT) and is_near(line.right, TABLE_RIGHT)
    is_right_size = all(is_text(cell, TINY) for cell in line.cells)
    return is_in_place and is_right_size and len(line.cells) == len(COLUMNS)


def _take_row(below: Text, header: Text, price: Text, start: float) -> Row | None:
    """Takes the row around its gross price, if every line of it is where it must be."""
    distance = price.top - start
    half_lines = round(distance / HALF_LINE)
    height = half_lines * HALF_LINE
    is_in_place = is_near(distance, height, ROW_TOLERANCE)
    if half_lines < 0 or not is_in_place:
        return None
    top, bottom = price.top - height, price.top + height
    region = below.within(top=top + ROOM_ABOVE, bottom=bottom + ROOM_BELOW)
    cells = _split_cells(region, header)
    if cells is None or not _is_centred(cells, price, half_lines + 1):
        return None
    return Row(cells, (), bottom + ROW)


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


def _is_centred(cells: Cells, price: Text, count: int) -> bool:
    """Tells whether the lines of the name stand around the middle of the row, and every other cell in it."""
    names = cells[NAME]
    if len(names) != count or not is_block(names, LINE):
        return False
    top = price.top - HALF_LINE * (count - 1)
    others = [cells[name] for name in COLUMNS[1:]]
    are_beside = all(_is_beside(lines, price) for lines in others)
    return are_beside and is_near(names[0].top, top, TOLERANCE)


def _is_beside(lines: Lines, price: Text) -> bool:
    """Tells whether a cell has one line, which is on that of the gross price."""
    are_level = [is_near(line.top, price.top) for line in lines]
    return are_level == [True]


def _split_cells(region: Text, header: Text) -> Cells | None:
    """Puts each text into its column by the edge at which that is aligned. If one has no such edge, none is certain."""
    cells: dict[str, list[Text]] = defaultdict(list)
    for cell in region.cells:
        name = _find_column(cell, header)
        if name is None:
            return None
        cells[name].append(cell)
    return cells


def _find_column(cell: Text, header: Text) -> str | None:
    if not is_text(cell, ROW_SIZE):
        return None
    if is_near(cell.left, header.left):
        return NAME
    for name, edge in zip(COLUMNS, header.cells, strict=True):
        # The name is aligned at its other side.
        if name != NAME and is_near(cell.right, edge.right, EDGE_TOLERANCE):
            return name
    return None
