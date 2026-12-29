"""Reads the table with what happened to the payment, such as its authorization."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, cells, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.amounts import AMOUNT
from deterministic_parser.schemas.invoice.transaction_details.v0001.dates import parse_short_date
from deterministic_parser.schemas.invoice.transaction_details.v0001.texts import has_label

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Section, Sheet


class ActivityRow(NamedTuple):
    """The amounts of a row."""

    gross: Decimal
    fee: Decimal
    net: Decimal


class _Edges(NamedTuple):
    """The edges at which the columns are aligned; those of the amounts are the right ones."""

    day: float
    kind: float
    details: float
    gross: float
    fee: float
    net: float


class _Line(NamedTuple):
    """A line of the table, cut at the edges of its columns."""

    day: Text
    kind: Text
    details: Text
    # Only the middle line of a row has the date and the amounts.
    gross: Text
    fee: Text
    net: Text


def read_activities(sheet: Sheet, section: Section, currency: Currency) -> list[ActivityRow]:
    """Reads the table. A row without all its amounts stays a leftover."""
    document = sheet.document
    table = cells.find_table(document, section.lines, labels.ACTIVITY_COLUMNS)
    if table is None:
        return []
    document.label(section.heading, labels.ACTIVITY)
    reader = _ActivityReader(sheet, _find_edges(table.header), currency)
    pages = map(reader.read_page, table.pages)
    return [row for rows in pages for row in rows]


def _find_edges(header: Lines) -> _Edges:
    lefts = [cell.left for cell in header]
    rights = [cell.right for cell in header]
    return _Edges(*lefts[:3], *rights[3:])


def _split(edges: _Edges, line: Text) -> _Line:
    """Cuts a line from the right. The amounts end at the edges of their headers, and long ones nearly touch."""
    rest, net = cells.cut_after(line, edges.fee)
    rest, fee = cells.cut_after(rest, edges.gross)
    rest, gross = cells.split_end(rest, AMOUNT)
    day, texts = cells.cut_before(rest, edges.kind)
    kind, details = cells.cut_before(texts, edges.details)
    return _Line(day, kind, details, gross, fee, net)


class _ActivityReader:
    """Reads the rows below a header."""

    def __init__(self, sheet: Sheet, edges: _Edges, currency: Currency) -> None:
        self._document = sheet.document
        self._frame = sheet.frame
        self._edges = edges
        self._currency = currency

    def read_page(self, page: Lines) -> list[ActivityRow]:
        """Reads the rows of a page, on which each row is complete."""
        lines = [_split(self._edges, line) for line in page]
        middles = [line for line in lines if line.net]
        places = [line.net for line in middles]
        kinds = cells.assemble(self._frame, places, [line.kind for line in lines])
        details = cells.assemble(self._frame, places, [line.details for line in lines])
        rows = map(self._read_row, middles, kinds, details, strict=True)
        return list(filter(None, rows))

    def _read_row(self, middle: _Line, kind: Lines, details: Lines) -> ActivityRow | None:
        """Reads a row if every text stands in its column, and none tells of a payment that came back."""
        parsed = self._parse_row(middle)
        if parsed is None or not self._are_texts(middle, kind, details):
            return None
        currency = self._currency
        row = self._document.data.add_row("activities")
        row.read("day", middle.day, convert=parse_short_date)
        row.read("kind", *kind)
        row.read("details", *details)
        row.read("gross_amount", middle.gross, convert=currency.parse_paid)
        row.read("fee_amount", middle.fee, convert=currency.parse)
        row.read("net_amount", middle.net, convert=currency.parse_paid)
        return parsed

    def _parse_row(self, line: _Line) -> ActivityRow | None:
        frame, edges = self._frame, self._edges
        are_columns = [
            cells.is_amount(frame, line.gross, edges.gross),
            cells.is_amount(frame, line.fee, edges.fee),
            cells.is_amount(frame, line.net, edges.net),
        ]
        gross = self._currency.parse_paid(line.gross.text)
        fee = self._currency.parse(line.fee.text)
        net = self._currency.parse_paid(line.net.text)
        if gross is None or fee is None or net is None:
            return None
        if not all(are_columns):
            return None
        return ActivityRow(gross, fee, net)

    def _are_texts(self, middle: _Line, kind: Lines, details: Lines) -> bool:
        frame, edges = self._frame, self._edges
        width = cells.measure_column(frame, edges.kind, edges.details)
        are_columns = [
            cells.is_cell(frame, [middle.day], edges.day),
            cells.is_cell(frame, kind, edges.kind),
            cells.is_cell(frame, details, edges.details) or not details,
        ]
        is_clear = not any(map(_has_other_meaning, (*kind, *details)))
        is_date = parse_short_date(middle.day.text) is not None
        return is_date and is_clear and all(are_columns) and blocks.are_full(frame, kind, width)


def _has_other_meaning(line: Text) -> bool:
    return has_label(line) or labels.tells_of_return(line.text)
