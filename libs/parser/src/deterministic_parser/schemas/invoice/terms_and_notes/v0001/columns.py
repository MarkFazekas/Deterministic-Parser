"""Finds the columns of the table by its headers, because their edges move with the longest price."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import TABLE_INDENT
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.labels import NAME, NUMBER_HEADERS

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import Frame

# In units of the font size. Columns that are nearer look like one text.
CLEAR_GAP = 0.4
HEADER_COUNT = 4
# Behind the price.
OTHER_COUNT = 2


class Headers(NamedTuple):
    """The line with the headers of the four columns."""

    line: Text
    name: Text
    price: Text
    quantity: Text
    subtotal: Text

    @property
    def are_known(self) -> bool:
        """Tells whether the numbers have the known labels."""
        pairs = self.pair_numbers()
        return all(label.is_known(cell.text) for cell, label in pairs)

    def pair_numbers(self) -> Iterator[tuple[Text, Label]]:
        """Pairs the headers of the numbers with their labels."""
        cells = (self.price, self.quantity, self.subtotal)
        return zip(cells, NUMBER_HEADERS, strict=True)


class Numbers(NamedTuple):
    """The three numbers of an item."""

    price: Text
    quantity: Text
    subtotal: Text

    @property
    def is_clear(self) -> bool:
        """Tells whether the price and the quantity are clearly two texts."""
        gap = self.quantity.left - self.price.right
        return gap >= CLEAR_GAP * self.price.size


def find_headers(frame: Frame, line: Text) -> Headers | None:
    """Finds the headers in a line. That of the names may have any wording."""
    cells = line.cells
    texts = list(filter(frame.is_text, cells))
    if len(cells) != HEADER_COUNT or len(texts) != HEADER_COUNT:
        return None
    indent = TABLE_INDENT * frame.unit
    starts_at_left = frame.is_near(line.left, frame.left + indent)
    ends_at_right = frame.is_near(line.right, frame.right - indent)
    headers = Headers(line, *cells)
    is_wide = starts_at_left and ends_at_right
    return headers if is_wide and headers.are_known else None


def claim_headers(document: Document, frame: Frame, headers: Sequence[Headers]) -> None:
    """Claims the labels in the first line with headers, and in each one that is repeated at the top of a page."""
    _claim_line(document, headers[0])
    for before, repeated in pairwise(headers):
        if frame.is_first(before.line, repeated.line):
            _claim_line(document, repeated)


def split_name(frame: Frame, headers: Headers, line: Text) -> tuple[Text | None, Text]:
    """Splits a line into the name at the left edge, if there is one, and the rest."""
    first = line.cells[0]
    is_at_left = frame.is_near(first.left, headers.name.left)
    if is_at_left and frame.is_text(first):
        return first, line.leave_out(first)
    return None, line


def split_numbers(frame: Frame, headers: Headers, line: Text) -> Numbers | None:
    """Splits a line at the right edge of the prices.

    A long price can nearly touch the quantity. So each number has to stand exactly below its header: the price and the
    subtotal end there, and the quantity has the same middle. A digit more on either side of the edge moves one of them.
    """
    edge = headers.price.right
    price = line.within(right=edge)
    others = line.within(left=edge).cells
    if len(others) != OTHER_COUNT:
        return None
    numbers = Numbers(price, *others)
    if not all(map(frame.is_text, numbers)):
        return None
    middles = map(_find_middle, (numbers.quantity, headers.quantity))
    is_below = (
        frame.is_near(price.right, edge),
        frame.is_near(numbers.subtotal.right, headers.subtotal.right),
        frame.is_near(*middles),
    )
    return numbers if all(is_below) else None


def _claim_line(document: Document, headers: Headers) -> None:
    document.label_by_place(headers.name, NAME)
    for cell, label in headers.pair_numbers():
        document.label(cell, label)


def _find_middle(text: Text) -> float:
    return (text.left + text.right) / 2
