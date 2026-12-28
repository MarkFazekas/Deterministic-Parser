"""Reads the product and its price, which stand in the middle of the same row."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import join_amount
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import TOLERANCE, USUAL_SIZE
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import has_label

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.details import Details
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.parts import Parts

# As a part of the width.
PRODUCT_START = 0.15
# All lengths are in points at the usual scale.
PRODUCT_LINE = 18
# The row is at least as high as the picture of the product, which can be higher than usual.
PICTURE_HEIGHT = 30
PRICE_WIDTH = 110
# From the last line of the part above to the row. Without any details, that is the paid amount.
DETAILS_TO_ROW = 68.56
AMOUNT_TO_ROW = 115.84
ROW_TO_SUBTOTAL = 42.75
# The row at the top of a page.
PAGE_TOP = 71.54


class Row(NamedTuple):
    """The lines of the product and of its price."""

    product: Lines
    price: Lines

    @property
    def height(self) -> float:
        """The height without a picture that is higher than usual."""
        line_count = max(len(self.product), len(self.price))
        return max(line_count * PRODUCT_LINE, PICTURE_HEIGHT)


def read_product(document: Document, parts: Parts, details: Details | None, currency: Currency) -> Decimal | None:
    """Reads the row, if all of its lines are where they must be."""
    frame = parts.frame
    row = _find_row(frame, parts.product)
    if row is None or not _fits(parts, row, details):
        return None
    price = currency.parse_charge(join_amount(frame, row.price, PRICE_WIDTH))
    if price is None or any(map(has_label, row.product)):
        return None
    document.data.read("product", *row.product)
    return document.data.read("price", *row.price, convert=lambda _: price)


def _find_row(frame: Frame, lines: Lines) -> Row | None:
    """Splits the lines into the two columns, whose middles must be at the same height."""
    cells = [cell for line in lines for cell in line.cells]
    price = [cell for cell in cells if frame.is_near(cell.right, frame.right)]
    product = [cell for cell in cells if cell not in price]
    start = frame.place(PRODUCT_START)
    if not price or not frame.start_at(product, start):
        return None
    if not frame.are_columns(USUAL_SIZE, PRODUCT_LINE, product, price):
        return None
    is_level = frame.is_near(_find_middle(product or price), _find_middle(price))
    return Row(product, price) if is_level else None


def _find_middle(lines: Lines) -> float:
    return (lines[0].top + lines[-1].top) / 2


def _fits(parts: Parts, row: Row, details: Details | None) -> bool:
    """Tells whether the space above the row equals that below it, so that no other text has come into it.

    A high picture adds the same space to both.
    """
    frame = parts.frame
    lines = row.product or row.price
    # From the first line up to the top of the row.
    text_height = len(lines) * PRODUCT_LINE
    inside = (row.height - text_height) / 2
    above = _measure_above(parts, lines[0], details) - inside
    subtotal = parts.rows[0]
    if subtotal.page != lines[0].page:
        return abs(above) <= TOLERANCE
    below = frame.measure(lines[0], subtotal) + inside
    below -= row.height + ROW_TO_SUBTOTAL
    is_equal = abs(above - below) <= TOLERANCE
    return is_equal and min(above, below) >= -TOLERANCE


def _measure_above(parts: Parts, line: Text, details: Details | None) -> float:
    """Measures how much further down the row starts than usual."""
    frame = parts.frame
    before = details.last_line if details else parts.paid[-1]
    if before.page != line.page:
        return line.top / frame.unit - PAGE_TOP
    if details is None:
        return frame.measure(before, line) - AMOUNT_TO_ROW
    return frame.measure(before, line) - DETAILS_TO_ROW - details.form.extra
