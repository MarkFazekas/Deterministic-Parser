"""Finds the columns of the table, whose places depend on the content."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.linkedin.v0001.frame import (
    COLUMN_GAP,
    SAME_EDGE,
    SMALL_SIZE,
    is_near,
    is_text,
)
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import HEADERS

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

    Lines = Sequence[Text]

# The headers of the columns are smaller, so they start a little further inside than the text below them.
INDENT = 0.75
ITEM_LEFT = 27.75
# The header is aligned here too, or it ends a little further inside.
PRICE_RIGHT = 584.25
# The space between the longest text of a description and the rate.
PADDING = 6.35


class Numbers(NamedTuple):
    """The cells of a row beside its description."""

    item: Text
    rate: Text
    quantity: Text
    price: Text

    def are_placed(self, headers: Headers) -> bool:
        """Tells whether each of them is a single text at the edge of its column."""
        lefts = (ITEM_LEFT, headers.rate_left, headers.quantity_left)
        aligned = zip(self[:3], lefts, strict=True)
        if not all(is_text(cell, left) for cell, left in aligned):
            return False
        gap = self.price.left - self.quantity.right
        is_aligned = is_near(self.price.right, PRICE_RIGHT)
        return gap >= COLUMN_GAP and is_aligned and is_text(self.price, self.price.left)


class Headers(NamedTuple):
    """The headers on one page."""

    line: Text
    # In the order of the columns.
    cells: Lines

    def are_placed(self) -> bool:
        """Tells whether they are single texts in their order, and the outer ones at the edges of the table."""
        lefts = [cell.left for cell in self.cells]
        are_texts = [is_text(cell, cell.left, SMALL_SIZE) for cell in self.cells]
        if lefts != sorted(lefts) or not all(are_texts):
            return False
        price = self.cells[-1]
        ends = is_near(price.right, PRICE_RIGHT, INDENT + SAME_EDGE)
        return ends and is_near(lefts[0] - INDENT, ITEM_LEFT)

    @property
    def description_left(self) -> float:
        """The left edge of the descriptions."""
        return self.cells[1].left - INDENT

    @property
    def rate_left(self) -> float:
        """The left edge of the rates."""
        return self.cells[2].left - INDENT

    @property
    def description_right(self) -> float:
        """The right edge that no description crosses."""
        return self.rate_left - PADDING

    @property
    def quantity_left(self) -> float:
        """The left edge of the quantities."""
        return self.cells[3].left - INDENT


def find_headers(line: Text) -> Headers | None:
    """Finds the five headers, if the line has nothing else. Two of them can stand as near as two words."""
    found = [line.find_words(label) for label in HEADERS]
    headers = Headers(line, [cell for cell in found if cell])
    if not all(found) or not headers.are_placed():
        return None
    return headers if line.pick(headers.cells) == line else None


def claim_headers(document: Document, headers: Sequence[Headers]) -> None:
    """Claims the headers of all pages."""
    for header in headers:
        for cell, label in zip(header.cells, HEADERS, strict=True):
            document.label(cell, label)


def split_description(headers: Headers, body: Text) -> tuple[Lines, Text]:
    """Returns the lines of the descriptions, and what stands beside them."""
    before, right = body.cut_before(headers.rate_left)
    left, description = before.cut_before(headers.description_left)
    return description.lines, body.pick((left, right))


def split_numbers(headers: Headers, line: Text) -> Numbers | None:
    """Splits the cells beside a description, if all four are there and nothing else is."""
    item, rest = line.cut_before(headers.rate_left)
    rate, others = rest.cut_before(headers.quantity_left)
    quantity = others.search(r"^\S+")
    price = others.search(r"\S+$")
    if quantity is None or price is None:
        return None
    if others.pick((quantity, price)) != others:
        return None
    numbers = Numbers(item, rate, quantity, price)
    return numbers if numbers.are_placed(headers) else None
