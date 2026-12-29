"""Finds the items: a row with a value in every column, more lines of the name, and a text over the whole width."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    CELL,
    CELL_RIGHT,
    NEXT_LINE,
    find_middle,
    follows,
    is_left,
    is_right,
    is_same,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.header import Header

TO_FIRST_ITEM = (23, 24.3)
TO_DETAILS = (17, 18.2)
# To the next item or to the summary. An item without details keeps the space for them.
BELOW_NAME = (28.2, 29.6)
BELOW_DETAILS = (22.2, 24.3)
# A number with decimals, at the end of a name and at the start of several amounts.
QUANTITY = r"-?[0-9][0-9 ]*,[0-9]+$"
AMOUNT = r"^-?[0-9](?:[0-9 ]*[0-9])?,[0-9]+"
# The place of the VAT rate in a row.
RATE = 4


class Cells(NamedTuple):
    """The values of a row, from left to right."""

    name: Text
    quantity: Text
    unit: Text
    unit_price: Text
    vat_rate: Text
    vat_amount: Text
    net_amount: Text
    gross_amount: Text


class Row(NamedTuple):
    """An item."""

    cells: Cells
    names: Sequence[Text]
    details: Sequence[Text] = ()

    @property
    def last_line(self) -> Text:
        """The last line, from which the distance to the next part counts."""
        lines = (*self.names, *self.details)
        return lines[-1]

    def leads_to(self, line: Text) -> bool:
        """Tells whether the next part can start at a line."""
        step = BELOW_DETAILS if self.details else BELOW_NAME
        return follows(self.last_line, line, step)


def find_rows(header: Header, lines: Sequence[Text]) -> Sequence[Row]:
    """Finds the items below a header. A line that does not follow the one before is in none of them."""
    rows: list[Row] = []
    for line in lines:
        cells = _split_row(header, line)
        if cells and _can_start(header, rows, line):
            rows.append(Row(cells, (cells.name,)))
        elif rows and is_left(line, CELL):
            rows[-1] = _add_line(rows[-1], line)
    return rows


def _can_start(header: Header, rows: Sequence[Row], line: Text) -> bool:
    """Tells whether an item can start at a line, which depends on what is above it."""
    if rows:
        return rows[-1].leads_to(line)
    return follows(header.lines[-1], line, TO_FIRST_ITEM)


def _add_line(row: Row, line: Text) -> Row:
    """Adds a line to the name or the details, if it stands where the next one of them does."""
    is_next = follows(row.last_line, line, NEXT_LINE)
    is_first = not row.details and follows(row.last_line, line, TO_DETAILS)
    if is_first or (is_next and row.details):
        return row._replace(details=(*row.details, line))
    if is_next and line.right < row.cells.quantity.left:
        return row._replace(names=(*row.names, line))
    return row


def _split_row(header: Header, line: Text) -> Cells | None:
    """Cuts a line before each column that has a left edge, up to the three amounts, which only their decimals part.

    The VAT rate stands in the middle of its column, so it has to lie clearly apart from the value before it.
    """
    labels = Cells(*header.labels)
    name, rest = _cut_name(line, labels.quantity.left)
    found = list(name.cells)
    for label in (*labels[2:RATE], labels.vat_amount):
        before, rest = rest.cut_before(label.left)
        found += before.cells
    found += _split_amounts(rest)
    if len(found) != len(labels):
        return None
    cells = Cells(*found)
    return cells if _are_aligned(cells, labels) else None


def _cut_name(line: Text, edge: float) -> tuple[Text, Text]:
    """Cuts a line before the quantity, which a long name can nearly touch.

    A digit at the end of such a name could belong to the quantity. Then the number does not start at the edge.
    """
    name, rest = line.cut_before(edge)
    if name or rest:
        return name, rest
    first = line.cells[0]
    quantity = first.search(QUANTITY)
    if quantity and is_left(quantity, edge):
        name = first.leave_out(quantity)
    return name, line.leave_out(name)


def _split_amounts(text: Text) -> Iterator[Text]:
    """Splits the cells with amounts behind the decimals of each, because large ones nearly touch."""
    for cell in text.cells:
        rest = cell
        while rest:
            amount = rest.search(AMOUNT) or rest
            yield amount
            rest = rest.leave_out(amount)


def _are_aligned(cells: Cells, labels: Cells) -> bool:
    """Tells whether each value stands at the edge of its column, or in the middle of it."""
    for name, cell in cells._asdict().items():
        label = getattr(labels, name)
        if name == "vat_rate":
            is_aligned = cell.is_single and is_same(find_middle(cell), find_middle(label))
        elif name == "gross_amount":
            is_aligned = is_right(cell, CELL_RIGHT)
        else:
            is_aligned = is_left(cell, label.left)
        if not is_aligned:
            return False
    return True
