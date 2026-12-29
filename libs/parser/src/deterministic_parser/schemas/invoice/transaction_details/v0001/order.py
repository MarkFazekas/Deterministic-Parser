"""Reads the items of the order and their total."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, cells, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.amounts import AMOUNT, parse_quantity
from deterministic_parser.schemas.invoice.transaction_details.v0001.sums import is_product

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Section, Sheet

# What stands in front of the number of an item, and instead of it.
ITEM_MARK = "Item #"
NO_ITEM_ID = "-"
ITEM_ID = re.compile(r"(?=.*[0-9])\S+")


class OrderRow(NamedTuple):
    """The amounts of an item."""

    quantity: Decimal
    price: Decimal
    subtotal: Decimal


class Order(NamedTuple):
    """What the sums need."""

    rows: list[OrderRow]
    total: Decimal | None


class _Edges(NamedTuple):
    """The edges at which the columns are aligned."""

    item_id: float
    name: float
    quantity: float
    price: float
    # The right one.
    subtotal: float


class _Line(NamedTuple):
    """A line of the table, cut at the edges of its columns."""

    item_id: Text
    name: Text
    # The quantity, the price and the subtotal; only the middle line of an item has them.
    numbers: Text


class _Numbers(NamedTuple):
    """The numbers of an item as they are printed."""

    quantity: Text
    price: Text
    subtotal: Text


def read_order(sheet: Sheet, section: Section, currency: Currency) -> Order:
    """Reads the table. A row without all its numbers stays a leftover."""
    table = cells.find_table(sheet.document, section.lines, labels.ORDER_COLUMNS)
    if table is None:
        return Order([], None)
    sheet.document.label(section.heading, labels.ORDER)
    edges = _find_edges(table.header)
    reader = _OrderReader(sheet, edges, currency)
    pages = [[_split(edges, line) for line in page] for page in table.pages]
    total = reader.read_total(pages[-1])
    rows = map(reader.read_rows, pages)
    return Order([row for page in rows for row in page], total)


def _find_edges(header: Lines) -> _Edges:
    lefts = [cell.left for cell in header]
    subtotal = header[-1]
    # The last left edge is replaced, because the subtotals end at the right one.
    return _Edges(*lefts)._replace(subtotal=subtotal.right)


def _split(edges: _Edges, line: Text) -> _Line:
    texts, numbers = cells.cut_before(line, edges.quantity)
    item_id, name = cells.cut_before(texts, edges.name)
    return _Line(item_id, name, numbers)


class _OrderReader:
    """Reads the rows below a header."""

    def __init__(self, sheet: Sheet, edges: _Edges, currency: Currency) -> None:
        self._document = sheet.document
        self._frame = sheet.frame
        self._edges = edges
        self._currency = currency
        self._parse = currency.parse_positive

    def read_total(self, page: list[_Line]) -> Decimal | None:
        """Takes the last line of the table, if it is the total, which has nothing but a label and an amount."""
        last = page[-1].item_id if page else None
        if last is None or not labels.PURCHASE_TOTAL.is_known(last.text):
            return None
        label, name, printed = page.pop()
        is_label = cells.is_cell(self._frame, [label], self._frame.left)
        is_amount = cells.is_amount(self._frame, printed, self._edges.subtotal)
        if name or not is_label or not is_amount:
            return None
        total = self._document.data.read("order_total", printed, convert=self._parse)
        if total is not None:
            self._document.label(label, labels.PURCHASE_TOTAL)
        return total

    def read_rows(self, lines: list[_Line]) -> list[OrderRow]:
        """Reads the items of a page, on which each item is complete."""
        middles = [line.numbers for line in lines if line.numbers]
        item_ids = cells.assemble(self._frame, middles, [line.item_id for line in lines])
        names = cells.assemble(self._frame, middles, [line.name for line in lines])
        rows = map(self._read_row, middles, item_ids, names, strict=True)
        return list(filter(None, rows))

    def _read_row(self, middle: Text, item_id: Lines, name: Lines) -> OrderRow | None:
        quantity, amounts = cells.cut_before(middle, self._edges.price)
        numbers = _Numbers(quantity, *cells.split_end(amounts, AMOUNT))
        parsed = self._parse_row(numbers)
        are_texts = self._is_item_id(item_id) and self._is_name(name)
        if parsed is None or not are_texts:
            return None
        row = self._document.data.add_row("items")
        first, *others = item_id
        if first.text == NO_ITEM_ID:
            self._document.fixed_text(first, NO_ITEM_ID)
        else:
            self._document.fixed_text(first, ITEM_MARK)
            row.read("item_id", first.search(rf"(?<={ITEM_MARK} ).+"), *others)
        row.read("name", *name)
        row.read("quantity", numbers.quantity, convert=parse_quantity)
        row.read("price", numbers.price, convert=self._parse)
        row.read("subtotal", numbers.subtotal, convert=self._parse)
        return parsed

    def _parse_row(self, numbers: _Numbers) -> OrderRow | None:
        """Understands the numbers of an item if each of them stands in its column."""
        frame, edges = self._frame, self._edges
        are_columns = [
            cells.is_cell(frame, [numbers.quantity], edges.quantity),
            cells.is_cell(frame, [numbers.price], edges.price),
            cells.is_amount(frame, numbers.subtotal, edges.subtotal),
        ]
        quantity = parse_quantity(numbers.quantity.text)
        price = self._parse(numbers.price.text)
        subtotal = self._parse(numbers.subtotal.text)
        if quantity is None or price is None or subtotal is None:
            return None
        if not all(are_columns):
            return None
        row = OrderRow(quantity, price, subtotal)
        # Two numbers beside each other look like one with thousands, and only a price shows which of them it is.
        is_clear = " " not in numbers.quantity.text or (price and is_product(row))
        return row if is_clear else None

    def _is_name(self, lines: Lines) -> bool:
        edges = self._edges
        width = cells.measure_column(self._frame, edges.name, edges.quantity)
        is_cell = cells.is_cell(self._frame, lines, edges.name)
        return is_cell and blocks.are_full(self._frame, lines, width)

    def _is_item_id(self, lines: Lines) -> bool:
        """Tells whether the lines are the number of an item, which has no space, or the sign for none."""
        if not cells.is_cell(self._frame, lines, self._edges.item_id):
            return False
        text = "".join(line.text for line in lines)
        if text == NO_ITEM_ID:
            return True
        number = text.removeprefix(ITEM_MARK).lstrip()
        if not text.startswith(ITEM_MARK) or not ITEM_ID.fullmatch(number):
            return False
        width = cells.measure_column(self._frame, self._edges.item_id, self._edges.name)
        # The number can also start on the second line.
        is_mark_alone = lines[0].text == ITEM_MARK
        start = 1 if is_mark_alone else 0
        beginning = lines[: start + 1]
        is_mark_full = blocks.are_full(self._frame, beginning, width)
        return is_mark_full and blocks.are_broken(self._frame, lines[start:], width)
