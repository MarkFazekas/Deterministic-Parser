"""Finds and reads what is below the header of the table."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.closing import find_closing, read_help, read_note
from deterministic_parser.schemas.invoice.hotmart.v0001.items import find_items, read_items
from deterministic_parser.schemas.invoice.hotmart.v0001.table import claim_repeated_headers
from deterministic_parser.schemas.invoice.hotmart.v0001.total_rows import find_start
from deterministic_parser.schemas.invoice.hotmart.v0001.totals import find_totals, read_totals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.closing import Closing
    from deterministic_parser.schemas.invoice.hotmart.v0001.items import Item
    from deterministic_parser.schemas.invoice.hotmart.v0001.labels import Language
    from deterministic_parser.schemas.invoice.hotmart.v0001.table import Table
from deterministic_parser.schemas.invoice.hotmart.v0001.totals import Totals


class Below(NamedTuple):
    """The items, the totals and the small print."""

    items: Sequence[Item]
    totals: Totals
    closing: Closing

    @property
    def labels(self) -> list[Text]:
        """The texts that are labels by their places."""
        label = self.closing.help_label
        return [*self.totals.label_texts, *([label] if label else [])]


def find_below(document: Document, table: Table, lines: Sequence[Text]) -> Below:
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


def read_below(document: Document, table: Table, below: Below, language: Language) -> None:
    """Reads the parts below the header."""
    items = read_items(document, table, below.items, below.totals.style)
    read_totals(document, below.totals, items, language)
    read_note(document, below.closing.note, below.totals.asterisk)
    read_help(document, table.frame, below.closing, language)
