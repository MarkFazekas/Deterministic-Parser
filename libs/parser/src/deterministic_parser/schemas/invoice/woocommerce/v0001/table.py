"""Finds the rows of the table and the two totals by the places of their lines."""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import LINE

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame, Lines

# From the top of one line to the top of the next.
HEADER_TO_ROW = 21
ROW = 27
# It is 0.75 less if nothing is between the title and the table.
HEADER_TO_TOTALS = 36
ROW_TO_TOTALS = 42
SUBTOTAL_TO_TOTAL = 21.75
# From the top of a page to a repeated header or to a total.
PAGE_START = 37.2
TOTAL_COUNT = 2
TOTAL_TOLERANCE = 1


class Row(NamedTuple):
    """The texts of an item."""

    names: list[Text]
    quantity: Text
    amount: Text


class Total(NamedTuple):
    """The label and the amount of a total."""

    label: Text
    amount: Text


class Table(NamedTuple):
    """The headers of all pages, the items, the totals, and the lines below them."""

    headers: Lines
    rows: list[Row]
    totals: tuple[Total, ...]
    rest: Lines


class _Reader:
    """Goes down line by line, and stops at the first one that is not in its place."""

    def __init__(self, frame: Frame, header: Text) -> None:
        self.headers = [header]
        self.rows: list[Row] = []
        self._frame = frame
        self._last = header

    def add(self, line: Text) -> bool:
        """Takes the next line, and tells whether it belongs to the items."""
        is_taken = self._add_header(line) or self._add_row(line)
        is_taken = is_taken or self._add_name(line)
        if is_taken:
            self._last = line
        return is_taken

    def can_end(self, subtotal: Text) -> bool:
        """Tells whether the totals can start here."""
        distance = HEADER_TO_TOTALS if self._is_first else ROW_TO_TOTALS
        is_below = self._frame.follows(self._last, subtotal, distance)
        return is_below or self._starts_next_page(subtotal)

    @property
    def _is_first(self) -> bool:
        """Tells whether the line above is a header."""
        return self._last in self.headers

    def _starts_next_page(self, line: Text) -> bool:
        return is_next_start(self._frame, self._last, line)

    def _add_header(self, line: Text) -> bool:
        first = self.headers[0]
        is_same = line.text == first.text and self._has_same_edges(line, first)
        is_repeated = is_same and self._starts_next_page(line)
        if is_repeated:
            self.headers.append(line)
        return is_repeated

    def _has_same_edges(self, line: Text, header: Text) -> bool:
        pairs = zip(line.cells, header.cells, strict=False)
        distances = [cell.left - above.left for cell, above in pairs]
        return self._frame.is_near(max(map(abs, distances)), 0)

    def _add_row(self, line: Text) -> bool:
        frame = self._frame
        name, others = line.cut_before(frame.quantity)
        quantity, amount = others.cut_before(frame.price)
        are_texts = (
            frame.is_text(name, frame.left),
            frame.is_text(quantity, frame.quantity),
            frame.is_text(amount, frame.price),
        )
        distance = HEADER_TO_ROW if self._is_first else ROW
        is_row = all(are_texts) and frame.follows(self._last, line, distance)
        if is_row:
            self.rows.append(Row([name], quantity, amount))
        return is_row

    def _add_name(self, line: Text) -> bool:
        """Adds a line to a description that had no space for more. A row is never broken over two pages."""
        frame = self._frame
        if self._is_first or not frame.is_text(line, frame.left):
            return False
        names = self.rows[-1].names
        is_wrapped = frame.is_wrapped(names[-1], line, frame.description_width)
        is_next = is_wrapped and frame.follows(names[-1], line, LINE)
        if is_next:
            names.append(line)
        return is_next


def is_next_start(frame: Frame, before: Text, line: Text) -> bool:
    """Tells whether a line is the first one of the next page."""
    is_next = line.page == before.page + 1
    return is_next and frame.starts_page(line, PAGE_START)


def find_table(document: Document, frame: Frame, header: Text) -> Table:
    """Finds the parts below the first header."""
    lines = list(_list_lines(document, header))
    reader = _Reader(frame, header)
    # The first line that does not belong to the items stops the reader.
    items = list(takewhile(reader.add, lines))
    rest = lines[len(items) :]
    totals = _find_totals(frame, rest[:TOTAL_COUNT])
    if totals and not reader.can_end(totals[0].label):
        totals = ()
    below = rest[len(totals) :]
    return Table(reader.headers, reader.rows, totals, below)


def _list_lines(document: Document, header: Text) -> Iterator[Text]:
    first_page, *others = document.pages
    yield from first_page.within(top=header.bottom).lines
    for page in others:
        yield from page.lines


def _find_totals(frame: Frame, lines: Lines) -> tuple[Total, ...]:
    """Finds the subtotal and the total, which are always there and have no other row between or above them."""
    split = [_split(frame, line) for line in lines]
    totals = tuple(filter(None, split))
    if len(totals) != TOTAL_COUNT:
        return ()
    subtotal, total = (row.label for row in totals)
    is_below = frame.follows(subtotal, total, SUBTOTAL_TO_TOTAL)
    return totals if is_below or is_next_start(frame, subtotal, total) else ()


def _split(frame: Frame, line: Text) -> Total | None:
    label, amount = line.cut_before(frame.price)
    has_label = _is_near(frame, label, frame.quantity)
    is_total = has_label and _is_near(frame, amount, frame.price)
    return Total(label, amount) if is_total else None


def _is_near(frame: Frame, text: Text, edge: float) -> bool:
    """Tells whether a text is at the edge of a column. A total in bold letters can need a little more space."""
    if not text or not frame.is_near(text.left, edge, TOTAL_TOLERANCE):
        return False
    return frame.is_text(text, text.left)
