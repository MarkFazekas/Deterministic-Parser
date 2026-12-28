"""Knows the columns of the table, and reads its header, which is repeated on the next pages."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import DESCRIPTION_START
from deterministic_parser.schemas.invoice.digistore24.v0001.labels import COLUMNS, has_label

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame

UNIT_PRICE = "unit_price"
QUANTITY = "quantity"
TOTAL_PRICE = "total_price"
NUMBERS = (UNIT_PRICE, QUANTITY, TOTAL_PRICE)
# In units of the usual font size.
NUMBERS_TO_TABLE = 2.5
# Between a product number and the description, or a description and the unit price.
NARROWEST_GAP = 0.4


class Row(NamedTuple):
    """The cells of a line of the table. A part is empty where the line has nothing."""

    product: Text
    description: Text
    numbers: dict[str, Text]

    @property
    def has_label(self) -> bool:
        """Tells whether a text starts with a label that has another place."""
        return has_label(self.product) or has_label(self.description)


class Table:
    """The places of the columns."""

    def __init__(self, frame: Frame, header: Text) -> None:
        """Takes the first header."""
        self.frame = frame
        self.header = header
        self.start = frame.place(DESCRIPTION_START)
        self.gap = NARROWEST_GAP * frame.unit
        ends = [cell.right for cell in header.cells[1:]]
        self.ends = dict(zip(NUMBERS, ends, strict=True))

    def split(self, line: Text) -> Row | None:
        """Splits a line into its columns, or returns nothing if a text is at no place of the table."""
        has_size = [self.frame.has_size(cell, 1) for cell in line.cells]
        if not all(has_size):
            return None
        numbers = self._find_numbers(line)
        used = tuple(numbers.values())
        text = line.pick(cell for cell in line.cells if cell not in used)
        # A long product number comes so near to the description that the two are one cell.
        middle = self.start - self.gap / 2
        product = text.within(right=middle)
        description = text.within(left=middle)
        ends = [number.left for number in used]
        ends.append(self.ends[UNIT_PRICE])
        if not self._is_in(description, self.start, min(ends)):
            return None
        product_end = self.start - self.gap
        is_clear = self._is_in(product, self.frame.left, product_end)
        return Row(product, description, numbers) if is_clear else None

    def _find_numbers(self, line: Text) -> dict[str, Text]:
        """Finds the cells in the columns of the numbers."""
        names = [self._find_column(cell) for cell in line.cells]
        pairs = zip(names, line.cells, strict=True)
        return {name: cell for name, cell in pairs if name}

    def _find_column(self, cell: Text) -> str | None:
        """Finds the column of a number, whose right edge is that of the header."""
        before = self.start
        for name, end in self.ends.items():
            starts_inside = cell.left > before + self.gap
            if starts_inside and self.frame.is_same(cell.right, end):
                return name
            before = end
        return None

    def _is_in(self, text: Text, start: float, end: float) -> bool:
        """Tells whether a part of a line is empty or a single text that starts here and ends before the end."""
        if not text:
            return True
        is_usual = self.frame.has_size(text, 1)
        is_aligned = is_usual and self.frame.is_same(text.left, start)
        return is_aligned and text.right <= end and len(text.cells) == 1


def find_header(frame: Frame, lines: Sequence[Text]) -> int:
    """Returns the place of the header: the first line without digits whose four parts reach both edges."""
    for place, line in enumerate(lines):
        has_columns = len(line.cells) == len(COLUMNS)
        is_possible = has_columns and _reaches_edges(frame, line)
        if is_possible and line.search("[0-9:]") is None:
            return place
    message = "The header of the table is missing"
    raise SchemaError(message)


def read_header(document: Document, table: Table, above: Text) -> None:
    """Reads the labels of the columns, whose places say what they are."""
    header = table.header
    pairs = zip(header.cells, COLUMNS, strict=True)
    is_accepted = [document.label_by_place(*pair) for pair in pairs]
    is_near = table.frame.follows(above, header, NUMBERS_TO_TABLE)
    if not is_near or not all(is_accepted):
        message = "The header of the table is not as expected"
        raise SchemaError(message)


def drop_repeated_headers(document: Document, table: Table, lines: Iterable[Text]) -> list[Text]:
    """Claims the header at the top of the next pages, and returns the other lines."""
    header = table.header
    rest = []
    page = header.page
    for line in lines:
        is_first = line.page != page
        page = line.page
        if is_first and _is_same_line(table.frame, line, header):
            document.fixed_text(line, header.text)
        else:
            rest.append(line)
    return rest


def _reaches_edges(frame: Frame, line: Text) -> bool:
    return frame.is_same(line.left, frame.left) and frame.reaches_end(line)


def _is_same_line(frame: Frame, line: Text, header: Text) -> bool:
    if line.text != header.text:
        return False
    lefts = [cell.left for cell in line.cells]
    usual = [cell.left for cell in header.cells]
    return all(map(frame.is_same, lefts, usual, strict=True))
