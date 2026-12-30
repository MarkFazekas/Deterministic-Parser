"""Goes through the lines of the tables from top to bottom, and claims headers and amounts."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.yettel.v0001.claims import unexpected
from deterministic_parser.schemas.invoice.yettel.v0001.places import split_row
from deterministic_parser.schemas.invoice.yettel.v0001.records import Amounts

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Fields, Label, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.places import Cells, Column

    # The labels of columns, by their ends.
    Labels = Mapping[float, Label]
    ParseAmount = Callable[[str], Decimal | None]


class Header(NamedTuple):
    """The header of a table."""

    lines: int
    # The label of each column, which can take several lines, by the edge at which that of the next one can begin.
    labels: Labels
    # The ends of the columns with the currency behind their label.
    priced: Collection[float]


def make_header(lines: int, words: Labels, amounts: Labels) -> Header:
    """Makes a header from the labels of its columns. Those of amounts have the currency behind them."""
    columns = {**words, **amounts}
    ordered = {end: columns[end] for end in sorted(columns)}
    return Header(lines, ordered, frozenset(amounts))


class Rows:
    """The lines of some pages that are not read yet, from top to bottom.

    Every line must be the one that the layout has at its place. Otherwise nobody knows what the next ones are, so
    reading stops there, and all that is left is a leftover.
    """

    def __init__(self, claims: Claims, bodies: Iterable[Text]) -> None:
        """Takes the part of each page with the lines."""
        self.claims = claims
        self._bodies = {body.page: body for body in bodies if body}
        self._lines = [line for body in self._bodies.values() for line in body.lines]
        self._next = 0

    @property
    def upcoming(self) -> Text | None:
        """The next line."""
        rest = self._lines[self._next :]
        return rest[0] if rest else None

    @property
    def is_new_page(self) -> bool:
        """Tells whether the next line is on another page than the last one that was taken."""
        line = self.upcoming
        return bool(line and self._next and line.page != self.page)

    @property
    def page(self) -> int:
        """The number of the page of the last line that was taken."""
        return self._lines[self._next - 1].page

    def take(self) -> Text:
        """Takes the next line."""
        line = self.upcoming
        if line is None:
            message = "A table ends before its last row"
            raise SchemaError(message)
        self._next += 1
        return line

    def take_header(self, header: Header) -> None:
        """Claims the header of a table, all lines of which are on one page."""
        lines = [self.take() for _ in range(header.lines)]
        if len({line.page for line in lines}) > 1:
            raise unexpected(lines[-1])
        printed = self._bodies[lines[0].page].pick(lines)
        start = -float("inf")
        for end, label in header.labels.items():
            cell = printed.within(left=start, right=end)
            start = end
            if end in header.priced:
                self.claims.require_priced(cell, label)
            else:
                self.claims.require(cell, label)

    def take_cells(self, columns: Sequence[Column], header: Header | None = None) -> Cells:
        """Takes a row and splits it into its columns. A table that goes on at the next page repeats its header there."""
        if header and self.is_new_page:
            self.take_header(header)
        line = self.take()
        cells = split_row(line, columns)
        if cells is None:
            raise unexpected(line)
        return cells

    def take_labelled(self, columns: Sequence[Column], label: Label, header: Header | None = None) -> Cells:
        """Takes a row that has a label and all its other columns."""
        cells = self.take_cells(columns, header)
        self.claims.require(cells[columns[0].name], label)
        return cells

    def finish(self) -> None:
        """Makes sure that nothing is left."""
        if self.upcoming:
            raise unexpected(self.upcoming)


def read_all(
    fields: Fields,
    cells: Cells,
    pattern: str,
    convert: ParseAmount,
) -> Amounts:
    """Reads the three amounts of a row, whose fields have names such as "items_{}"."""
    name = pattern.format
    net = fields.read(name("net"), cells["net"], convert=convert)
    vat = fields.read(name("vat"), cells["vat"], convert=convert)
    gross = fields.read(name("gross"), cells["gross"], convert=convert)
    if net is None or vat is None or gross is None:
        raise missing(cells.values())
    return Amounts(net, vat, gross)


def missing(cells: Iterable[Text]) -> SchemaError:
    """Makes the error about a row in which a column is empty or has a text of another form."""
    printed = " ".join(cell.text for cell in cells if cell)
    return SchemaError(f'"{printed}" is not a row as the layout prints it')
