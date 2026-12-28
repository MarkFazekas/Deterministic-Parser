"""Reads the table with the items, which may continue on the next pages."""

from math import isclose
from typing import TYPE_CHECKING

from deterministic_parser.schema import Columns, Label, SchemaError
from deterministic_parser.schemas.invoice.wise_web.v0001.amounts import parse_number, read_if_clear
from deterministic_parser.schemas.invoice.wise_web.v0001.check import SAME_SIZE, is_same_place
from deterministic_parser.schemas.invoice.wise_web.v0001.sums import ItemAmounts

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text

COLUMNS = (
    Label("description", "Description"),
    Label("unit cost", "Unit cost"),
    Label("quantity", "QTY"),
    Label("amount", "Amount"),
)
NUMBERS = ("unit_cost", "quantity", "amount")
# The total is a fifth larger than the other text. Labels in the grid and the lines that a browser adds are smaller.
TYPICAL_SIZE = 1.1
SIZE_TOLERANCE = 0.15


class Table:
    """The place of the table, which also tells where the text below it belongs."""

    def __init__(self, header: Text) -> None:
        """Takes the first header."""
        self.header = header
        self.size = header.size
        self.unit_cost = header.cells[1]

    def take_left_side(self, line: Text) -> Text:
        """Returns what is not right of the unit costs, such as the terms."""
        return line.within(right=self.unit_cost.right)

    def take_right_side(self, line: Text) -> Text:
        """Returns what is right of the unit costs, such as the totals."""
        return line.within(left=self.unit_cost.right)

    def is_at_the_end(self, text: Text) -> bool:
        """Tells whether a text ends where the table ends."""
        return is_same_place(text.right, self.header.right, self.size)

    def has_same_size(self, text: Text) -> bool:
        """Tells whether a text is as large as the header, like all text except for the title, labels and the total."""
        return isclose(text.size, self.size, rel_tol=SAME_SIZE)

    def has_content(self, line: Text) -> bool:
        """Tells whether a line belongs to the invoice, and not to what a browser adds at the edges of the page."""
        start, end = self.header.left, self.header.right
        left = line.left
        starts_before = left < start and not is_same_place(left, start, self.size)
        ends_after = line.right > end and not self.is_at_the_end(line)
        if starts_before or ends_after:
            return False
        return all(map(self._has_usual_size, line.cells))

    def _has_usual_size(self, cell: Text) -> bool:
        return isclose(cell.size / self.size, TYPICAL_SIZE, abs_tol=SIZE_TOLERANCE)


def find_table(pages: Sequence[Text]) -> Table:
    """Finds the first header, which is the first line with four parts, preferably in a known wording."""
    lines = [line for page in pages for line in page.lines]
    column_count = len(COLUMNS)
    lines = [line for line in lines if len(line.cells) == column_count]
    # A header has no digits, while a line of the table has.
    possible = [line for line in lines if line.search("[0-9]") is None]
    headers = list(filter(_is_known, possible)) or possible
    if not headers:
        message = "The header of the table is missing"
        raise SchemaError(message)
    return Table(headers[0])


def read_header(document: Document, table: Table) -> list[Text]:
    """Reads the header on all pages, and returns the lines of the table and of what follows it."""
    header = table.header
    for cell, label in zip(header.cells, COLUMNS, strict=True):
        document.label_by_place(cell, label)
    first_page = document.pages[header.page - 1]
    regions = [first_page.within(top=header.bottom)]
    for page in document.pages[header.page :]:
        same = [line for line in page.lines if line.text == header.text]
        repeated = page.pick(same)
        if repeated:
            document.fixed_text(repeated, header.text)
        regions.append(page.within(top=repeated.bottom) if repeated else page)
    lines = [line for region in regions for line in region.lines]
    return list(filter(table.has_content, lines))


def read_items(document: Document, table: Table, lines: Iterable[Text]) -> list[ItemAmounts]:
    """Reads the items. A line without a number continues the item above it, which may be on the page before."""
    columns = Columns(table.header, "description", *NUMBERS)
    descriptions: list[list[Text]] = []
    amounts: list[dict[str, Text]] = []
    for line in lines:
        cells = columns.split(line)
        numbers = {name: cells[name] for name in NUMBERS if cells[name]}
        lefts = [cell.left for cell in numbers.values()]
        if numbers:
            descriptions.append([])
            amounts.append(numbers)
        if descriptions:
            # A number is aligned to the right, so a long one reaches further to the left than its header.
            end = min([table.unit_cost.left, *lefts])
            descriptions[-1].append(line.within(right=end))
    pairs = zip(descriptions, amounts, strict=True)
    return [_read_item(document, *pair) for pair in pairs]


def _read_item(document: Document, description: list[Text], numbers: dict[str, Text]) -> ItemAmounts:
    row = document.data.add_row("items")
    row.read("description", *description)
    cells = [(name, numbers.get(name)) for name in NUMBERS]
    return ItemAmounts(*(read_if_clear(row, *cell, parse_number) for cell in cells))


def _is_known(line: Text) -> bool:
    pairs = zip(line.cells, COLUMNS, strict=True)
    return all(label.is_known(cell.text) for cell, label in pairs)
