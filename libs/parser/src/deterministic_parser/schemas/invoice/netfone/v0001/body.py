"""Finds the table, the summary and the notes on all pages."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency
from deterministic_parser.schemas.invoice.netfone.v0001.labels import COLUMNS, GROSS, NET
from deterministic_parser.schemas.invoice.netfone.v0001.notes import find_notes
from deterministic_parser.schemas.invoice.netfone.v0001.rows import Row, find_rows
from deterministic_parser.schemas.invoice.netfone.v0001.sections import Table, build_table
from deterministic_parser.schemas.invoice.netfone.v0001.sheet import SYMBOL
from deterministic_parser.schemas.invoice.netfone.v0001.summary import Summary, find_summary

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.netfone.v0001.sheet import Header, Sheet

# A word such as "Paid" is no currency.
OTHER_CURRENCY = r"[A-Z]{3}|\W"


class Headers(NamedTuple):
    """The labels of the columns, and the currency behind two of them."""

    labels: Sequence[Text]
    symbols: Sequence[Text]

    @property
    def symbol(self) -> str | None:
        """The currency as it is printed, if both columns have the same one."""
        printed = {text.text.strip("()") for text in self.symbols}
        symbol = printed.pop() if printed else ""
        is_currency = find_currency(symbol) or re.fullmatch(OTHER_CURRENCY, symbol)
        return symbol if is_currency and not printed else None


class Body(NamedTuple):
    """Everything from the header of the table to the last line."""

    headers: Headers
    table: Table
    summary: Summary | None
    notes: Mapping[str, Sequence[Text]]

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        yield from self.headers.labels
        yield from self.table.list_labels()
        if self.summary:
            yield from self.summary.list_labels()


def _split_headers(header: Header) -> Headers:
    """Splits the currency from the two headers that have one."""
    labels, symbols = [], []
    for cell, label in zip(header.cells, COLUMNS, strict=True):
        symbol = cell.search(SYMBOL) if label in {NET, GROSS} else None
        labels.append(cell.leave_out(symbol) if symbol else cell)
        symbols += [symbol] if symbol else []
    return Headers(labels, symbols)


def find_body(sheets: Sequence[Sheet]) -> Body:
    """Finds the parts. The summary is on the last page with a table."""
    headers = [sheet.header for sheet in sheets if sheet.header]
    rows: list[Row | None] = []
    lines: Sequence[Text] = ()
    for sheet in sheets:
        if sheet.header:
            lines = sheet.body
            rows += find_rows(sheet.header, lines)
    ending = [row for row in rows if row and row.is_summary]
    summary = find_summary(ending, lines)
    table = build_table(row for row in rows if row not in ending)
    notes = _find_notes(summary, sheets) if summary else {}
    return Body(_split_headers(headers[0]), table, summary, notes)


def _find_notes(summary: Summary, sheets: Sequence[Sheet]) -> Mapping[str, Sequence[Text]]:
    payable = summary.payable.label
    lines = [line for sheet in sheets for line in sheet.body if _is_below(line, payable)]
    return find_notes(payable, lines, [sheet.page for sheet in sheets])


def _is_below(line: Text, other: Text) -> bool:
    return (line.page, line.top) > (other.page, other.bottom)
