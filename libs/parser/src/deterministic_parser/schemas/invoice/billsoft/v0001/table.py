"""Finds the items: a description, a note that can be missing, and a row of numbers below them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001.frame import (
    ITEM_LEFT,
    are_below,
    follows,
    split_cells,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# From the top of one line to the top of the next.
FROM_HEADER = 17
FROM_ROW = 13.5
NEXT_LINE = 9.4
TO_NOTE = 16
TO_ROW = 13.3


class Cells(NamedTuple):
    """The numbers of an item, from left to right."""

    # With its unit.
    quantity: Text
    discount: Text
    unit_price: Text
    net: Text
    vat_rate: Text
    vat: Text
    gross: Text


class Row(NamedTuple):
    """An item. Its numbers are missing as long as they are not found."""

    names: Sequence[Text]
    notes: Sequence[Text] = ()
    cells: Cells | None = None

    @property
    def last_line(self) -> Text:
        """The last line, from which the distance to the next one counts."""
        if self.cells:
            return self.cells.quantity
        lines = (*self.names, *self.notes)
        return lines[-1]


def find_rows(header: Sequence[Text], lines: Sequence[Text]) -> Sequence[Row]:
    """Finds the items below a header. A line that does not follow the one before is in none of them."""
    rows: list[Row] = []
    if not header:
        return rows
    above = header[0]
    distance: float = FROM_HEADER
    for line in lines:
        if rows and not rows[-1].cells:
            rows[-1] = _continue(rows[-1], line, header)
            above, distance = rows[-1].last_line, FROM_ROW
        elif starts_at(line, ITEM_LEFT) and follows(above, line, distance):
            rows.append(Row((line,)))
    # Without its numbers, nobody can tell whether the last one is an item.
    return [row for row in rows if row.cells]


def _continue(row: Row, line: Text, header: Sequence[Text]) -> Row:
    """Adds a line to the description, to the note or as the numbers, if it stands where the next one of them does."""
    above = row.last_line
    if not starts_at(line, ITEM_LEFT):
        cells = split_cells(line) if follows(above, line, TO_ROW) else ()
        is_row = are_below(cells, header)
        return row._replace(cells=Cells(*cells)) if is_row else row
    is_next = follows(above, line, NEXT_LINE)
    if is_next and not row.notes:
        return row._replace(names=(*row.names, line))
    if is_next or (not row.notes and follows(above, line, TO_NOTE)):
        return row._replace(notes=(*row.notes, line))
    return row
