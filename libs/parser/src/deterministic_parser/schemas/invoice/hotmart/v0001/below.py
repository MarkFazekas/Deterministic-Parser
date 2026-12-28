"""Finds and reads what is below the header of the table."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.closing import find_closing, read_help, read_note
from deterministic_parser.schemas.invoice.hotmart.v0001.items import find_items, read_items
from deterministic_parser.schemas.invoice.hotmart.v0001.table import Table, claim_repeated_headers
from deterministic_parser.schemas.invoice.hotmart.v0001.total_rows import find_start, measure_euro
from deterministic_parser.schemas.invoice.hotmart.v0001.totals import find_totals, read_totals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.closing import Closing
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.hotmart.v0001.items import Item
from deterministic_parser.schemas.invoice.hotmart.v0001.totals import Totals


class Below(NamedTuple):
    """The items, the totals and the small print."""

    items: Sequence[Item]
    totals: Totals
    closing: Closing


def read_below(document: Document, frame: Frame, header: Text, lines: Sequence[Text]) -> None:
    """Reads the parts below the header."""
    table = Table(measure_euro(frame, lines), header)
    below = _find_below(document, table, lines)
    items = read_items(document, table, below.items, below.totals.style)
    read_totals(document, below.totals, items)
    read_note(document, below.closing.note, below.totals.asterisk)
    read_help(document, frame, below.closing.question)


def _find_below(document: Document, table: Table, lines: Sequence[Text]) -> Below:
    """Finds the parts below the header, which is repeated on later pages, also above the totals."""
    headers = claim_repeated_headers(document, table, lines)
    others = [line for line in lines if line not in headers]
    start = find_start(table.frame, others)
    end = lines.index(others[start])
    above = others[start - 1] if start else table.header
    totals = find_totals(table.frame, above, others[start:])
    rest = others[start + totals.line_count :]
    items = find_items(table, lines[:end], headers)
    return Below(items, totals, find_closing(table.frame, totals.last_line, rest))
