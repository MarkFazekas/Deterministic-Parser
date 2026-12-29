"""Reads what is below the header of the table, on all pages."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.stripe.v0001.amount_rows import read_totals
from deterministic_parser.schemas.invoice.stripe.v0001.closing import Closing
from deterministic_parser.schemas.invoice.stripe.v0001.header import Sheet, split_header
from deterministic_parser.schemas.invoice.stripe.v0001.items import find_items, read_items
from deterministic_parser.schemas.invoice.stripe.v0001.table import Table, find_marks, parse_mark
from deterministic_parser.schemas.invoice.stripe.v0001.totals import (
    HEADER_TO_TOTALS,
    ITEMS_TO_TOTALS,
    find_first_total,
    find_totals,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.stripe.v0001.header import Header
    from deterministic_parser.schemas.invoice.stripe.v0001.labels import Kind
    from deterministic_parser.schemas.invoice.stripe.v0001.pages import Page
    from deterministic_parser.schemas.invoice.stripe.v0001.totals import Totals


class Below:
    """The lines below the header, without the marks behind the tax rates."""

    def __init__(self, document: Document, frame: Frame, header: Header, pages: Sequence[Page]) -> None:
        """Claims the header where it is repeated, and finds the totals."""
        first, *others = pages
        below = first.body.within(top=header.last_line.bottom)
        repeated = [split_header(document, frame, header, page.body) for page in others]
        sheets = [Sheet(header.last_line, below.lines), *repeated]
        self._document = document
        self._pages = pages
        self._marks = find_marks(frame, _list_lines(sheets))
        self._table = Table(frame, header, self._marks)
        self._sheets = [sheet.leave_out(self._marks) for sheet in sheets]
        lines = _list_lines(self._sheets)
        start = find_first_total(frame, lines)
        self._above = lines[:start]
        self._rest = lines[start:]

    def read(self, kind: Kind, top: Mapping[str, str]) -> Totals:
        """Reads the items, the totals and the rest, and returns the totals. `top` has what the first lines say."""
        self._check_place()
        frame = self._table.frame
        totals = find_totals(frame, self._rest, kind)
        rest = self._rest[totals.line_count :]
        closing = Closing(self._document, frame, totals, rest)
        number = closing.note_number
        rows = [sheet.leave_out(self._rest) for sheet in self._sheets]
        found = find_items(self._table, rows)
        amounts = read_items(self._document, found, totals.currency, number)
        read_totals(self._document, totals, kind, amounts, item_count=len(found))
        printed = [parse_mark(mark.text) for mark in self._marks]
        numbers = [page.number for page in self._pages]
        closing.read(numbers, top, has_mark=number in printed)
        return totals

    def _check_place(self) -> None:
        """Makes sure that the totals are right below the items or the header, or start a page."""
        frame = self._table.frame
        first = self._rest[0]
        above = [line for line in self._above if line.page == first.page]
        header = self._sheets[first.page - 1].header
        if above:
            is_placed = frame.follows(above[-1], first, *ITEMS_TO_TOTALS)
        elif header:
            is_placed = frame.follows(header, first, *HEADER_TO_TOTALS)
        else:
            is_placed = frame.is_at_top(first)
        if not is_placed:
            message = "The totals are not below the items"
            raise SchemaError(message)


def _list_lines(sheets: Sequence[Sheet]) -> list[Text]:
    return [line for sheet in sheets for line in sheet.lines]
