"""Reads the rows of the table.

A row without a number belongs to the one above it, such as a discount. A small line below a row describes it.
"""

from itertools import count
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.amounts import (
    parse_money,
    parse_number,
    parse_price,
    parse_rate,
)
from deterministic_parser.schemas.invoice.elopage.v0001.table import (
    AMOUNT,
    DESCRIPTION,
    GROSS_PRICE,
    NET_PRICE,
    POSITION,
    QUANTITY,
    VAT_RATE,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterable, Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Fields, Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.elopage.v0001.table import Row, Table

    Header = Mapping[str, Text]
    Convert = Callable[[str], Decimal | None]

HEADER_LABELS: Mapping[str, Label] = MappingProxyType(
    {
        POSITION: labels.POSITION,
        DESCRIPTION: labels.DESCRIPTION,
        QUANTITY: labels.QUANTITY,
        NET_PRICE: labels.NET_PRICE,
        VAT_RATE: labels.VAT_RATE,
        GROSS_PRICE: labels.GROSS_PRICE,
        AMOUNT: labels.ROW_TOTAL,
    }
)
MARKS = frozenset(("*", "**"))


def list_header_texts(table: Table) -> list[tuple[Label, Text]]:
    """Lists the texts of the first header with the labels that must be there."""
    first = table.headers[0]
    return [(HEADER_LABELS[name], text) for name, text in first.items()]


def read_table(reader: Reader, table: Table, symbol: str) -> None:
    """Reads the headers and the rows, if the first header says what each column is."""
    first, *others = table.headers
    names = set()
    for column, text in first.items():
        if reader.claim(text, HEADER_LABELS[column]):
            names.add(column)
    for header in others:
        _read_repeated_header(reader, header, first)
    if POSITION in names:
        _read_rows(reader.document.data, table.rows, names, symbol)


def keep_symbol(parse: Callable[[str], Money | None], symbol: str) -> Convert:
    """Makes a function that understands an amount only if it is in the currency of the total."""

    def convert(text: str) -> Decimal | None:  # noqa: WPS430 -- it needs the symbol
        money = parse(text)
        return money.amount if money and money.symbol == symbol else None

    return convert


def _read_repeated_header(reader: Reader, header: Header, first: Header) -> None:
    for name, text in header.items():
        if name in first and text.text == first[name].text:
            reader.document.fixed_text(text, text.text)


def _read_rows(data: Fields, rows: Iterable[Row], names: Collection[str], symbol: str) -> None:
    """Reads the rows. The numbers count from 1, so a row whose number is missing or wrong does not go unnoticed."""
    numbers = count(start=1)
    for first, *others in _group(rows):
        if first.position is None:
            continue
        if first.position.text != str(next(numbers)):
            continue
        item = data.add_row("items")
        _read_row(item, first, names, symbol)
        for row in others:
            _read_row(item.add_row("adjustments"), row, names, symbol)


def _group(rows: Iterable[Row]) -> list[list[Row]]:
    """Puts each row with a number together with those below it.

    Nothing says for certain that a row at the top of a page belongs to the item on the page before.
    """
    groups: list[list[Row]] = []
    page = 0
    for row in rows:
        page_before, page = page, row.cells[DESCRIPTION].page
        if row.position or page != page_before:
            groups.append([row])
        else:
            groups[-1].append(row)
    return groups


def _read_row(fields: Fields, row: Row, names: Collection[str], symbol: str) -> None:
    fields.read(POSITION, row.position, convert=int)
    numbers: dict[str, Convert] = {
        QUANTITY: parse_number,
        NET_PRICE: keep_symbol(parse_price, symbol),
        GROSS_PRICE: keep_symbol(parse_money, symbol),
        AMOUNT: keep_symbol(parse_money, symbol),
    }
    if DESCRIPTION in names:
        fields.read(DESCRIPTION, *row.cells[DESCRIPTION].lines)
    for name, convert in numbers.items():
        if name in names:
            fields.read(name, *row.cells[name].lines, convert=convert)
    if VAT_RATE in names:
        _read_rate(fields, row.cells[VAT_RATE].lines[0])
    if row.details:
        fields.read("details", *row.details.lines)


def _read_rate(fields: Fields, cell: Text) -> None:
    """Reads the VAT rate, and the stars behind it that refer to a note below the totals."""
    rate = cell.search("^[^%]*%")
    if rate is None:
        return
    fields.read(VAT_RATE, rate, convert=parse_rate)
    mark = cell.within(left=rate.right)
    if mark.text in MARKS:
        fields.read("vat_mark", mark)
