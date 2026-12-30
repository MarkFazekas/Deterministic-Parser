"""Finds the rows of the items and of the VAT breakdown, whose number varies."""

from decimal import Decimal
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import STATUS
from deterministic_parser.schemas.invoice.dhl_duty.v0001.values import (
    parse_amount,
    parse_code,
    parse_name,
    parse_quantity,
    parse_unit_price,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims, Convert
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.places import Sheet


class Table(NamedTuple):
    """A table: its name, its columns with the forms of their values, and what stands at its end."""

    name: str
    columns: Mapping[str, Convert]
    # Each row has a number in this column.
    main: str
    end: str
    # What the row of the public charges leaves out if there are none.
    optional: frozenset[str] = frozenset()

    def place(self, column: str) -> str:
        """Returns the name of the place of a column."""
        return f"{self.name} {column}"


ITEMS = Table(
    name="items",
    columns=MappingProxyType(
        {
            "name": parse_name,
            "quantity": parse_quantity,
            "unit_price": parse_unit_price,
            "net": parse_amount,
            "vat_rate": parse_amount,
            "vat": parse_amount,
            "gross": parse_amount,
        }
    ),
    main="vat_rate",
    end="totals label",
)
RATES = Table(
    name="vat_rates",
    columns=MappingProxyType(
        {"code": parse_code, "name": parse_name, "rate": parse_amount, "base": parse_amount, "vat": parse_amount}
    ),
    main="rate",
    end="breakdown_vat label",
    optional=frozenset(("code", "name")),
)


class Row(NamedTuple):
    """The texts of a row, and those of them that are numbers."""

    cells: Mapping[str, Text]
    numbers: Mapping[str, Decimal]


class Rows(NamedTuple):
    """The rows of a table, and whether they are all that stands in it. Otherwise, their sum says nothing."""

    rows: Sequence[Row]
    are_all: bool

    @property
    def numbers(self) -> Sequence[Mapping[str, Decimal]]:
        """The numbers of each row."""
        return [row.numbers for row in self.rows]


def find_rows(sheet: Sheet, table: Table) -> Rows:
    """Finds the rows of a table. A row without all its parts is none."""
    main = table.place(table.main)
    found = [_find_row(sheet, table, first) for first in sheet.list_rows(main)]
    rows = [row for row in found if row]
    count = sum(len(row.cells) for row in rows)
    return Rows(rows, are_all=count == sheet.count_between(main, table.end))


def read_rows(claims: Claims, table: Table, rows: Sequence[Row]) -> None:
    """Reads the rows if each header is the right one."""
    are_known = [claims.label_at(table.place(column)) for column in table.columns]
    if not all(are_known) or not rows:
        return
    for row in rows:
        _read_row(claims, table, row)
    claims.found[table.name] = str(len(rows))


def _find_row(sheet: Sheet, table: Table, first: Text) -> Row | None:
    cells: dict[str, Text] = {}
    numbers: dict[str, Decimal] = {}
    for column, convert in table.columns.items():
        cell = sheet.find_beside(first, table.place(column))
        answer = convert(cell.text) if cell else None
        if cell and answer is not None:
            cells[column] = cell
        if isinstance(answer, Decimal):
            numbers[column] = answer
    missing = table.columns.keys() - cells.keys()
    is_empty = missing == table.optional and not any(numbers.values())
    return Row(cells, numbers) if is_empty or not missing else None


def _read_row(claims: Claims, table: Table, row: Row) -> None:
    fields = claims.document.data.add_row(table.name)
    for column, convert in table.columns.items():
        fields.read(column, row.cells.get(column), convert=convert)
    name = row.cells.get("name")
    if table is ITEMS:
        _check_item(claims, row)
    elif name:
        STATUS.warn_about_lines(claims.document, [name])


def _check_item(claims: Claims, row: Row) -> None:
    STATUS.warn_about_items(claims.document, [row.cells["name"]])
    if not row.numbers["net"]:
        warn_about_quantity(claims.document, row.cells["quantity"])
