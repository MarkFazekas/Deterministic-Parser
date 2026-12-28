"""Reads the table with the items, which may continue on the next pages."""

from math import inf, isclose
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Columns, Label, SchemaError
from deterministic_parser.schemas.invoice.wise_web.v0001.check import SAME_PLACE, SAME_SIZE, is_same_place
from deterministic_parser.schemas.invoice.wise_web.v0001.lines import take_lines
from deterministic_parser.schemas.money import parse_number
from deterministic_parser.schemas.spacing import drop_crowded, measure_distance
from deterministic_parser.schemas.sums import ItemAmounts
from deterministic_parser.schemas.text_flow import TextFlow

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
# From one line of a description to the next, in units of the font size. The next item is at least 1.35 away.
WRAPPED_DISTANCE = 1.05
DISTANCE_TOLERANCE = 0.1
# Between two lines of any other text.
LINE_DISTANCE = 1.2
# In points.
SAME_POINT = 1
# The space at the edges of each page, whatever the size of the print is. The lines of a browser stand in it.
PAPER_MARGIN = 25
# The other space above the content, in units of the font size.
TOP_SPACE = 1.7


class ItemLines(NamedTuple):
    """The text of an item: its description on each line, and its numbers, which are on the first one."""

    description: list[Text]
    numbers: dict[str, Text]


class Table:
    """The place of the table, which also tells where the text below it belongs."""

    def __init__(self, header: Text, pages: Sequence[Text]) -> None:
        """Takes the first header, and the pages, on which it may be repeated."""
        self.header = header
        self.size = header.size
        self.unit_cost = header.cells[1]
        # The layout has no text further to the left or to the right than this.
        self.start = header.left - SAME_PLACE * header.size
        self.end = header.right + SAME_PLACE * header.size
        later_pages = pages[header.page :]
        repeated = [line for page in later_pages for line in _find_repeated(header, page)]
        top = PAPER_MARGIN + TOP_SPACE * header.size
        self._flow = TextFlow.between(pages, (top, PAPER_MARGIN), headers=repeated)

    def is_at_the_start(self, text: Text) -> bool:
        """Tells whether a text starts where the table starts."""
        return is_same_place(text.left, self.header.left, self.size)

    def is_at_the_end(self, text: Text) -> bool:
        """Tells whether a text ends where the table ends."""
        return is_same_place(text.right, self.header.right, self.size)

    def goes_on(self, before: Text, after: Text) -> bool:
        """Tells whether a text can go on at the top of the next page."""
        return self._flow.goes_on(before, after, LINE_DISTANCE * self.size)

    def can_start(self, above: Text, block: Sequence[Text], distance: float) -> bool:
        """Tells whether a block can start below a line, or on the next page because it had no space."""
        return self._flow.can_start(above, block, distance * self.size)

    def take_connected(self, lines: Sequence[Text]) -> list[Text]:
        """Takes the lines of a text until a page break at which it does not go on."""
        return self._flow.take_connected(lines, LINE_DISTANCE * self.size)

    def take_usual_text(self, region: Text) -> Text:
        """Leaves out text of another size than the header; only the title, labels and the total have one."""
        return region.pick(filter(self._is_usual, region.cells))

    def has_content(self, line: Text) -> bool:
        """Tells whether a line belongs to the invoice, and not to what a browser adds at the edges of the page."""
        if line.left < self.start or line.right > self.end:
            return False
        return all(map(self._has_usual_size, line.cells))

    def _is_usual(self, cell: Text) -> bool:
        return isclose(cell.size, self.size, rel_tol=SAME_SIZE)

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
    return Table(headers[0], pages)


def read_header(document: Document, table: Table, pages: Sequence[Text]) -> list[Text]:
    """Reads the header on all pages, and returns the lines of the table and of what follows it."""
    header = table.header
    labels = zip(header.cells, COLUMNS, strict=True)
    is_accepted = [document.label_by_place(*pair) for pair in labels]
    if not all(is_accepted):
        message = "The header of the table has a label at the place of another one"
        raise SchemaError(message)
    first_page = pages[header.page - 1]
    regions = [first_page.within(top=header.bottom)]
    later_pages = pages[header.page :]
    regions += [_read_repeated_header(document, header, page) for page in later_pages]
    lines = [line for region in regions for line in region.lines]
    return list(filter(table.has_content, lines))


def _read_repeated_header(document: Document, header: Text, page: Text) -> Text:
    """Returns what is below the header on a later page, or the whole page if the table has ended."""
    repeated = page.pick(_find_repeated(header, page))
    if not repeated:
        return page
    document.fixed_text(repeated, header.text)
    return page.within(top=repeated.bottom)


def _find_repeated(header: Text, page: Text) -> list[Text]:
    return [line for line in page.lines if line.text == header.text]


def read_items(document: Document, table: Table, lines: Iterable[Text], labels: Text) -> list[ItemAmounts]:
    """Reads the items. Only a line at the distance of a wrapped line, or on a new page, continues the item above it.

    The labels above the table tell where a text that is too long can run into the table.
    """
    columns = Columns(table.header, "description", *NUMBERS)
    start = table.header.left
    items: list[ItemLines] = []
    above: Text | None = None
    for line in lines:
        cells = columns.split(line)
        numbers = {name: cells[name] for name in NUMBERS}
        # An item always has all three, also if they are zero. A lone number is a text that nobody can place.
        if all(numbers.values()):
            items.append(ItemLines([], numbers))
        elif not _is_wrapped(table, above, line):
            # It may be an item without numbers, and then what follows belongs to it.
            above = None
            continue
        above = line
        # A number is aligned to the right, so a long one reaches further to the left than its header.
        starts = [table.unit_cost, *filter(None, numbers.values())]
        text = line.take_column(right=min(number.left for number in starts))
        description = take_lines(_leave_out_foreign(text, labels), start)
        items[-1].description.extend(description)
    return [_read_item(document, item) for item in items]


def _is_wrapped(table: Table, above: Text | None, line: Text) -> bool:
    """Tells whether a line follows in the same text, maybe after empty lines. The next item is further away."""
    if above is None:
        return False
    distance = measure_distance(above, line)
    if distance == inf:
        return table.goes_on(above, line)
    line_count = max(1, round(distance / WRAPPED_DISTANCE))
    return isclose(distance, line_count * WRAPPED_DISTANCE, abs_tol=DISTANCE_TOLERANCE)


def _leave_out_foreign(text: Text, labels: Text) -> Text:
    """Leaves out what starts exactly where the second or the third column above the table starts."""
    _, *columns = [label.left for label in labels.cells]
    kept = []
    for cell in text.cells:
        is_foreign = [isclose(cell.left, left, abs_tol=SAME_POINT) for left in columns]
        if not any(is_foreign):
            kept.append(cell)
    return text.pick(kept)


def _read_item(document: Document, item: ItemLines) -> ItemAmounts:
    row = document.data.add_row("items")
    row.read("description", *drop_crowded(item.description))
    unit_cost, quantity, amount = map(item.numbers.get, NUMBERS)
    return ItemAmounts(
        row.read("unit_cost", unit_cost, convert=parse_number),
        row.read("quantity", quantity, convert=parse_number),
        row.read("amount", amount, convert=parse_number),
    )


def _is_known(line: Text) -> bool:
    pairs = zip(line.cells, COLUMNS, strict=True)
    return all(label.is_known(cell.text) for cell, label in pairs)
