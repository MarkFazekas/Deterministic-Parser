"""Knows the columns of the table, and reads its header, which is repeated on the next pages."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.hotmart.v0001.frame import TABLE_SIZE, is_single
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import COLUMNS, ITEM_COLUMN, NUMBER_COLUMN

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance, Frame
    from deterministic_parser.schemas.invoice.hotmart.v0001.labels import Language

# The left edges of the table and of its last three columns, and the right edge.
START = 24.3
QUANTITY_START = 283.6
PRICE_START = 353.2
TOTAL_START = 453.6
END = 553.6
AMOUNT_END = 549.6
# Between two lines of a row, and from the last line of a row to the next one.
TABLE_LINE: Distance = (14.9, 16.7)
ITEM_TO_ITEM: Distance = (19, 20.9)
# Between a text and the edges of its column.
PADDING = 1.5
# A text is centred with this accuracy.
SAME_MIDDLE = 0.8
# As a part of the font size. Some producers do not state how wide the sign of the euro is, so that everything behind it
# seems to stand further left.
EURO_WIDTH = 0.556


class Column(NamedTuple):
    """The left and the right edge of a column."""

    start: float
    end: float

    def cut(self, frame: Frame, line: Text) -> Text:
        """Returns the part of a line that is in this column."""
        left, right = map(frame.place, self)
        return line.within(left=left, right=right)

    def has(self, frame: Frame, part: Text) -> bool:
        """Tells whether a part is a single text of the table that touches no edge, so that none goes over an edge."""
        starts_inside = part.left > frame.place(self.start + PADDING)
        ends_inside = part.right < frame.place(self.end - PADDING)
        is_inside = starts_inside and ends_inside
        return is_inside and is_single(part) and frame.has_size(part, TABLE_SIZE)

    def is_centred(self, frame: Frame, part: Text) -> bool:
        """Tells whether the part is empty or stands in the middle of this column."""
        if not part:
            return True
        middle = frame.place((self.start + self.end) / 2)
        middles = [(part.left + end) / 2 for end in list_ends(part)]
        nearest = min(abs(each - middle) for each in middles)
        return nearest <= SAME_MIDDLE * frame.scale and self.has(frame, part)


AMOUNT_COLUMN = Column(TOTAL_START, END)
NUMBER_COLUMNS = (Column(QUANTITY_START, PRICE_START), Column(PRICE_START, TOTAL_START), AMOUNT_COLUMN)


class Row(NamedTuple):
    """The parts of a line of the table; a part is empty where the line has nothing."""

    number: Text
    description: Text
    # The quantity, the unit price and the total.
    numbers: tuple[Text, ...]


class Table:
    """The places of the columns."""

    def __init__(self, frame: Frame, header: Text) -> None:
        """Takes the first header."""
        self.frame = frame
        self.header = header
        self._columns = _find_columns(frame, header)

    def split(self, line: Text) -> Row | None:
        """Splits a line into its columns, or returns nothing if a text is not at its place."""
        parts = [column.cut(self.frame, line) for column in self._columns]
        number, description, *numbers = parts
        count = sum(len(part.indexes) for part in parts)
        is_whole = count == len(line.indexes) and self._are_at_their_places(parts)
        return Row(number, description, tuple(numbers)) if is_whole else None

    def _are_at_their_places(self, parts: Sequence[Text]) -> bool:
        """Tells whether the last part ends at the right edge, and the others are in the middle of their columns."""
        *others, amount = parts
        if amount and not is_amount(self.frame, amount):
            return False
        pairs = zip(self._columns, others, strict=False)
        are_centred = [column.is_centred(self.frame, part) for column, part in pairs]
        return all(are_centred)


def list_ends(text: Text) -> list[float]:
    """Lists where a text can end, which depends on whether the width of the sign of the euro is known."""
    if "€" in text.text:
        return [text.right, text.right + EURO_WIDTH * text.size]
    return [text.right]


def is_amount(frame: Frame, part: Text) -> bool:
    """Tells whether a text is a single one at the right edge of the table."""
    ends = [frame.is_at(end, AMOUNT_END) for end in list_ends(part)]
    return any(ends) and AMOUNT_COLUMN.has(frame, part)


def find_header(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the header: the first line without digits that has a text in the middle of each column."""
    for place, line in enumerate(lines):
        if _is_header(frame, line):
            return place
    message = "The header of the table is missing"
    raise SchemaError(message)


def read_header(document: Document, header: Text, language: Language) -> None:
    """Reads the labels of the columns. Only the places of the first two say for certain what they are."""
    for cell, label in zip(header.cells, COLUMNS, strict=True):
        if label in {NUMBER_COLUMN, ITEM_COLUMN}:
            is_read = document.label_by_place(cell, label)
        else:
            is_read = language.claim(document, cell, label)
        if not is_read:
            message = "The header of the table is not as expected"
            raise SchemaError(message)


def claim_repeated_headers(document: Document, table: Table, lines: Iterable[Text]) -> list[Text]:
    """Claims the headers at the top of the next pages, and returns them."""
    headers = []
    page = table.header.page
    for line in lines:
        is_first = line.page != page
        page = line.page
        if is_first and _is_same(table.frame, line, table.header):
            document.fixed_text(line, line.text)
            headers.append(line)
    return headers


def _find_columns(frame: Frame, header: Text) -> tuple[Column, ...]:
    """Finds the columns. The first is as wide as its longest number, and the "#" is in the middle of it."""
    cell = header.cells[0]
    middle = (cell.left + cell.right) / 2
    distance = (middle - frame.start) / frame.scale
    end = 2 * distance - START
    return Column(START, end), Column(end, QUANTITY_START), *NUMBER_COLUMNS


def _is_header(frame: Frame, line: Text) -> bool:
    if len(line.cells) != len(COLUMNS):
        return False
    pairs = zip(_find_columns(frame, line), line.cells, strict=True)
    are_centred = [column.is_centred(frame, cell) for column, cell in pairs]
    return all(are_centred) and line.search("[0-9]") is None


def _is_same(frame: Frame, line: Text, header: Text) -> bool:
    if line.text != header.text:
        return False
    # The texts are equal, so the lines are the same if both ends are.
    offsets = (line.left - header.left, line.right - header.right)
    return max(map(abs, offsets)) <= SAME_MIDDLE * frame.scale
