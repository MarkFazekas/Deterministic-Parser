"""Reads the subtotal, the coupon, the tax and the total."""

from itertools import compress, pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import Coupon, join_amount
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.coupon import find_coupon, read_coupon
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import TOTAL_SIZE, USUAL_SIZE
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import COUPON, SUBTOTAL, TAX, TOTAL
from deterministic_parser.schemas.money import parse_percentage

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.parts import Parts

# All lengths are in points at the usual scale, and all distances are from the top of one line to that of the next.
ROW_LINE = 18
TOTAL_LINE = 27
# From the last line of a row to the next one, and to the total.
ROW_DISTANCE = 33
TOTAL_DISTANCE = 49.3
# The amounts have a column of this width, but the total can use nearly the whole row.
AMOUNT_WIDTH = 77.25
TOTAL_WIDTH = 141
# Such as `Sales tax (8.25%)`.
TAX_NAME = r"^[^()]+(?=\s\()"
RATE = r"(?<=\()[0-9.]+%(?=\)$)"
TAX_MARKS = (r"\((?=[^()]+\)$)", r"\)$")


class Row(NamedTuple):
    """The lines of a label and those of its amount."""

    label: Lines
    amount: Lines


class Totals:
    """Reads the rows, and keeps the amounts to check whether they add up."""

    def __init__(self, document: Document, frame: Frame, currency: Currency) -> None:
        """Starts with nothing."""
        self.amounts: dict[str, Decimal] = {}
        self.coupon: Coupon | None = None
        self._document = document
        self._frame = frame
        self._currency = currency

    def read(self, parts: Parts) -> None:
        """Reads the rows in their order. One that is not known, or not in its place, stays a leftover."""
        readers = {SUBTOTAL: self._read_subtotal, COUPON: self._read_coupon, TAX: self._read_tax}
        waiting = list(readers)
        for row in _find_rows(self._frame, parts.rows):
            label = _find_label(row, waiting)
            if label:
                waiting = waiting[waiting.index(label) + 1 :]
                readers[label](row)
        self._read_total(parts)

    def _read_subtotal(self, row: Row) -> None:
        label, *others = row.label
        if not others and self._document.label(label, SUBTOTAL):
            self._read_amount("subtotal", row.amount)

    def _read_coupon(self, row: Row) -> None:
        page = self._document.pages[row.label[0].page - 1]
        coupon = find_coupon(self._frame, page, row.label, self._currency)
        printed = join_amount(self._frame, row.amount, AMOUNT_WIDTH)
        discount = self._currency.parse_discount(printed)
        if coupon is None or discount is None:
            return
        read_coupon(self._document, coupon)
        self._store("discount", row.amount, discount)
        self.coupon = Coupon(coupon.terms.rate, coupon.terms.amount, discount)

    def _read_tax(self, row: Row) -> None:
        line, *others = row.label
        name, rate = map(line.search, (TAX_NAME, RATE))
        if others or rate is None or not self._document.label(name, TAX):
            return
        percentage = self._document.data.read("tax_rate", rate, convert=parse_percentage)
        for mark in filter(None, map(line.search, TAX_MARKS)):
            self._document.fixed_text(mark, mark.text)
        self._read_amount("tax", row.amount)
        if percentage is not None:
            self.amounts["tax_rate"] = percentage

    def _read_total(self, parts: Parts) -> None:
        """Reads the total, whose label is on the first line of its amount."""
        frame = self._frame
        first, *others = parts.total
        above = parts.rows[-1]
        label = first.find_words(TOTAL)
        is_near = frame.follows(above, first, TOTAL_DISTANCE)
        if first.page == above.page and not is_near:
            return
        if label is None or not frame.is_text(label, TOTAL_SIZE):
            return
        amount = [first.leave_out(label), *others]
        is_column = frame.are_columns(TOTAL_SIZE, TOTAL_LINE, amount)
        if is_column and frame.end_at(amount, frame.right):
            self._read_amount("total", amount, TOTAL_WIDTH)
            self._document.label(label, TOTAL)

    def _read_amount(self, name: str, lines: Lines, width: float = AMOUNT_WIDTH) -> None:
        text = join_amount(self._frame, lines, width)
        amount = self._currency.parse_charge(text)
        if amount is not None:
            self._store(name, lines, amount)

    def _store(self, name: str, lines: Lines, amount: Decimal) -> None:
        self._document.data.read(name, *lines, convert=lambda _: amount)
        self.amounts[name] = amount


def _find_rows(frame: Frame, lines: Lines) -> list[Row]:
    """Puts the lines of each row together. A row that is not at its place is left out."""
    groups = [[lines[0]]]
    are_near = [True]
    for before, line in pairwise(lines):
        if frame.follows(before, line, ROW_LINE):
            groups[-1].append(line)
            continue
        groups.append([line])
        is_new_page = line.page != before.page
        are_near.append(is_new_page or frame.follows(before, line, ROW_DISTANCE))
    left = lines[0].left
    rows = [_split(frame, group, left) for group in compress(groups, are_near)]
    return list(filter(None, rows))


def _split(frame: Frame, lines: Lines, left: float) -> Row | None:
    """Splits the lines of a row into the label and the amount, which both start on the first line."""
    edge = frame.right - AMOUNT_WIDTH * frame.unit
    pairs = [line.cut_before(edge) for line in lines]
    label = [before for before, _ in pairs if before]
    amount = [after for _, after in pairs if after]
    is_beside = all(pairs[0])
    if not is_beside or not frame.start_at(label, left):
        return None
    if not frame.are_columns(USUAL_SIZE, ROW_LINE, label, amount):
        return None
    return Row(label, amount) if frame.end_at(amount, frame.right) else None


def _find_label(row: Row, waiting: list[Label]) -> Label | None:
    """Finds the label of a row that can come next. The subtotal is always the first."""
    possible = waiting[:1] if SUBTOTAL in waiting else waiting
    line = row.label[0]
    for label in possible:
        found = line.find_words(label)
        if found and found.left == line.left:
            return label
    return None
