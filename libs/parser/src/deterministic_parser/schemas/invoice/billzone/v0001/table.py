"""Finds the rows of the table, which can go on on the next pages below repeated headers, and the comment below them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001.check import TABLE_LEFT, is_item_header
from deterministic_parser.schemas.invoice.billzone.v0001.places import (
    TABLE,
    TINY,
    WORD_GAP,
    do_end_at,
    follows,
    is_between,
    is_near,
    is_text,
    is_text_from,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.labels import Pair
    from deterministic_parser.schemas.invoice.billzone.v0001.places import Distance, Lines
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader

    type Cells = Mapping[str, Text]

QUANTITY = "quantity"
UNIT = "unit"
UNIT_PRICE = "unit_price"
NET = "net"
RATE = "vat_rate"
VAT = "vat"
GROSS = "gross"
COLUMNS = (QUANTITY, UNIT, UNIT_PRICE, NET, RATE, VAT, GROSS)
RATE_COLUMNS = (RATE, NET, VAT, GROSS)
ITEM_CURRENCIES = (3, 4, 6, 7)
RATE_CURRENCIES = (1, 2, 3)
HEADER_LINES = 3
REPEATED_TOP = 34.9
COMMENT_LEFT = 21.5
# From the edge of the names to that of the quantities. Long amounts need wider columns, which move both to the left.
NAME_TO_QUANTITY = 48.5
# From the top of one line to the top of the next.
TO_SECOND = (10.8, 11.8)
TO_CURRENCY = (20.4, 21.6)
CURRENCY_TO_ROW: Distance = (10.2, 12.2)
NAME_LINE = (5.8, 8.4)
NAME_TO_ROW = (11.2, 12.6)
NAME_TO_COMMENT: Distance = (21.8, 24.6)
COMMENT_LINE: Distance = (11.3, 12.7)
COMMENT_GAP = (23.3, 24.7)
# How much lower the name stands than the numbers.
LOWERED = (0.9, 2.4)
SAME_HEIGHT = 0.5
FIRST_WORD = r"^\S+"


class Header(NamedTuple):
    """The three lines of a header: the English names, the second ones, and the currencies below the amounts."""

    names: Text
    seconds: Text
    currencies: Text

    def has_currencies(self, places: Sequence[int]) -> bool:
        """Tells whether there is a currency below each amount and nowhere else."""
        names = self.names.cells
        if len(names) <= max(places):
            return False
        ends = [names[place].right for place in places]
        return do_end_at(self.currencies.cells, ends)

    def is_aligned(self) -> bool:
        """Tells whether below each name stands one second wording, with the same left or right edge."""
        names, seconds = self.names.cells, self.seconds.cells
        if len(names) != len(seconds):
            return False
        return all(map(_is_aligned, names, seconds, strict=True))

    def repeats(self, other: Header) -> bool:
        """Tells whether both headers say the same."""
        return [line.text for line in self] == [line.text for line in other]


class Row(NamedTuple):
    """The lines of an item."""

    # The lines of the name.
    names: Lines
    cells: Cells

    @property
    def last(self) -> Text:
        """The last line of the name."""
        return self.names[-1]


class Table(NamedTuple):
    """The table on all pages, and the comment below it."""

    headers: Sequence[Header]
    rows: Sequence[Row]
    comment: Lines
    # The line above the sums.
    last: Text

    def can_go_on(self, part: Table) -> bool:
        """Tells whether a part on the next page belongs to this table. Its header is the same, at the top."""
        header = part.headers[0]
        is_at_top = is_near(header.names.top, REPEATED_TOP)
        return is_at_top and not self.comment and header.repeats(self.headers[0])

    def join(self, part: Table) -> Table:
        """Adds a part on the next page."""
        headers = [*self.headers, *part.headers]
        rows = [*self.rows, *part.rows]
        return Table(headers, rows, part.comment, part.last)


def find_header(lines: Lines, place: int, currencies: Sequence[int]) -> Header | None:
    """Puts the lines of a header together, if the ones below the names have the same edges."""
    parts = lines[place : place + HEADER_LINES]
    if len(parts) < HEADER_LINES:
        return None
    header = Header(*parts)
    names, seconds, below = header
    are_below = follows(names, seconds, TO_SECOND) and follows(names, below, TO_CURRENCY)
    if not are_below or not header.is_aligned():
        return None
    return header if header.has_currencies(currencies) else None


def find_table(pages: Sequence[Text], start: int) -> Table | None:
    """Finds the rows of all pages, up to the first one without a header. The first page has it after some lines."""
    parts = _find_parts(pages, start)
    table = next(parts, None)
    if table is None:
        return None
    for part in parts:
        if not table.can_go_on(part):
            break
        table = table.join(part)
    return table


def split_columns(line: Text, names: Sequence[str], ends: Sequence[float]) -> Cells | None:
    """Cuts a line at the right edges of its columns, or returns nothing if one is empty or has anything else.

    An edge is a cut even if two long amounts nearly touch, so only their places count and not the gap between them.
    """
    cells: list[Text] = []
    rest = line
    for end in ends:
        cell, after = rest.cut_after(end)
        # A text that crosses the edge is in neither part.
        if cell != rest.leave_out(after):
            return None
        cells.append(cell)
        rest = after
    if rest or not do_end_at(cells, ends):
        return None
    tops = [cell.top for cell in cells]
    is_even = is_near(min(tops), max(tops), SAME_HEIGHT)
    return dict(zip(names, cells, strict=True)) if is_even else None


def read_header(reader: Reader, header: Header, pairs: Sequence[Pair], currency: str) -> None:
    """Claims the names of the columns, and the currency below them if it is that of the total."""
    wordings = zip(header.names.cells, header.seconds.cells, pairs, strict=True)
    for name, second, pair in wordings:
        reader.claim_both(name, second, pair)
    for cell in header.currencies.cells:
        if cell.text == f"({currency})":
            reader.document.fixed_text(cell, cell.text)


def _is_aligned(name: Text, second: Text) -> bool:
    is_left = is_near(name.left, second.left)
    is_right = is_near(name.right, second.right)
    return is_text(second, TINY) and (is_left or is_right)


def _find_parts(pages: Sequence[Text], start: int) -> Iterator[Table]:
    place = start
    for page in pages:
        part = _find_part(page.lines, place)
        if part is None:
            return
        yield part
        place = 0


def _find_part(lines: Lines, place: int) -> Table | None:
    """Finds the header, the rows and the comment of one page."""
    header = find_header(lines, place, ITEM_CURRENCIES)
    if header is None or not is_item_header(header.names):
        return None
    below = lines[place + HEADER_LINES :]
    rows = _find_rows(header, below)
    if not rows:
        return Table([header], [], (), header.currencies)
    count = sum(len(row.names) for row in rows)
    last = rows[-1].last
    comment = _find_comment(last, below[count:])
    if comment:
        last = comment[-1]
    return Table([header], rows, comment, last)


def _find_rows(header: Header, lines: Lines) -> list[Row]:
    """Finds the rows below a header, up to the first line that belongs to none."""
    ends = [cell.right for cell in header.names.cells[1:]]
    edge = ends[0] - NAME_TO_QUANTITY
    rows: list[Row] = []
    above, distance = header.currencies, CURRENCY_TO_ROW
    for line in lines:
        if rows and _is_name_line(rows[-1], line, edge):
            row: Row | None = _join(rows.pop(), line)
        else:
            row = _make_row(line, ends) if follows(above, line, distance) else None
        if row is None:
            break
        rows.append(row)
        above, distance = row.last, NAME_TO_ROW
    return rows


def _join(row: Row, line: Text) -> Row:
    return Row((*row.names, line), row.cells)


def _make_row(line: Text, ends: Sequence[float]) -> Row | None:
    name, numbers = line.cut_after(ends[0] - NAME_TO_QUANTITY)
    cells = split_columns(line.leave_out(name), COLUMNS, ends)
    if cells is None or not numbers or not is_text_from(name, TABLE_LEFT, TABLE):
        return None
    is_lowered = is_between(name.top - cells[QUANTITY].top, LOWERED)
    return Row((name,), cells) if is_lowered else None


def _is_name_line(row: Row, line: Text, edge: float) -> bool:
    """Tells whether a line goes on with a name, because its first word did not fit on the line above."""
    above = row.last
    word = line.search(FIRST_WORD)
    is_below = is_text_from(line, TABLE_LEFT, TABLE) and follows(above, line, NAME_LINE)
    if word is None or not is_below:
        return False
    gap = 0 if above.text.endswith("-") else WORD_GAP * above.size
    return above.right + gap + word.right - word.left > edge


def _find_comment(above: Text, lines: Lines) -> Lines:
    """Finds the lines below the last row, which can have empty ones between them."""
    found: list[Text] = []
    distances = [NAME_TO_COMMENT]
    for line in lines:
        is_next = any(follows(above, line, distance) for distance in distances)
        if not is_next or not is_text_from(line, COMMENT_LEFT):
            break
        found.append(line)
        above, distances = line, [COMMENT_LINE, COMMENT_GAP]
    return found
