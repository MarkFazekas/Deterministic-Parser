"""Cuts the lines of the table at the right edges of its columns.

Two amounts can be nearer to each other than one font size, so the edges of the headers tell the columns apart and not
the gaps. All columns but the first end at the right edge of their header.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    LINE,
    SAME_EDGE,
    ends_at,
    follows,
    is_near,
    is_text,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines

    type Cells = Mapping[str, Text]

NAME = "name"
QUANTITY = "quantity"
UNIT_PRICE = "unit_price"
NET = "net"
RATE = "vat_rate"
VAT = "vat"
GROSS = "gross"
COLUMNS = (NAME, QUANTITY, UNIT_PRICE, NET, RATE, VAT, GROSS)
NUMBERS = COLUMNS[1:]
AMOUNTS = (NET, VAT, GROSS)
# Some files have the code of the VAT further right than the rates.
CODE_EDGE = 1.6


class Row(NamedTuple):
    """The lines of a row, cut into columns."""

    lines: Lines
    cells: Sequence[Cells]
    # The small print below the name.
    note: Lines = ()

    @property
    def last(self) -> Text:
        """The lowest line."""
        return (*self.lines, *self.note)[-1]

    def list_parts(self, name: str) -> Lines:
        """Lists the texts of a column, or none if they do not follow each other from the first line on."""
        column = [cells.get(name) for cells in self.cells]
        parts = list(filter(None, column))
        return parts if parts == column[: len(parts)] else ()

    def join(self, name: str) -> str:
        """Returns the text of a column."""
        return "\n".join(part.text for part in self.list_parts(name))

    def add_line(self, line: Text, cells: Cells) -> Row:
        """Adds a line below the others."""
        lines = (*self.lines, line)
        return self._replace(lines=lines, cells=(*self.cells, cells))

    def add_note(self, line: Text) -> Row:
        """Adds a line of small print."""
        return self._replace(note=(*self.note, line))


def split_line(line: Text, header: Text) -> Cells | None:
    """Cuts a line into its cells, or returns nothing if a text is not at the edge of its column or crosses it."""
    edges = [cell.right for cell in header.cells]
    cells = _cut_columns(line, edges[1:])
    if cells is None:
        return None
    cells |= _split_name(cells[QUANTITY], edges[1])
    found = {name: cell for name, cell in cells.items() if cell}
    numbers = [found.get(name) for name in NUMBERS]
    are_right = map(_is_at_edge, NUMBERS, numbers, edges[1:], strict=True)
    are_texts = map(is_text, found.values())
    return found if all(are_right) and all(are_texts) else None


def goes_on(row: Row, line: Text) -> bool:
    """Tells whether a line is the next one of a row."""
    last = row.lines[-1]
    return not row.note and follows(last, line, LINE)


def _cut_columns(line: Text, edges: Sequence[float]) -> dict[str, Text] | None:
    """Cuts a line at the right edges. A text behind the last one, or across any of them, belongs to no column."""
    cells: dict[str, Text] = {}
    rest = line
    for name, edge in zip(NUMBERS, edges, strict=True):
        cell, after = rest.cut_after(edge)
        kept = len(cell.indexes) + len(after.indexes)
        if kept < len(rest.indexes):
            return None
        cells[name] = cell
        rest = after
    return None if rest else cells


def _is_at_edge(name: str, cell: Text | None, edge: float) -> bool:
    tolerance = CODE_EDGE if name == RATE else SAME_EDGE
    return cell is None or is_near(cell.right, edge, tolerance)


def _split_name(both: Text, edge: float) -> Cells:
    """Splits the name from the quantity, which has the right edge."""
    parts = both.cells
    if not parts or not ends_at(parts[-1], edge):
        return {NAME: both, QUANTITY: both.leave_out(both)}
    quantity = parts[-1]
    return {NAME: both.leave_out(quantity), QUANTITY: quantity}
