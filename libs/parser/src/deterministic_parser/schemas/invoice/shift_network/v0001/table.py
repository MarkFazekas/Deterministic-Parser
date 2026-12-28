"""Knows the columns of the purchases, whose places depend on the longest texts."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.shift_network.v0001.amounts import QUANTITY
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import BLOCK, END, NARROWEST_GAP
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import COLUMNS, has_label
from deterministic_parser.schemas.invoice.shift_network.v0001.rows import cut_amount

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.shift_network.v0001.labels import Labels
    from deterministic_parser.schemas.invoice.shift_network.v0001.rows import Amount

# In units of the usual font size.
DESCRIPTION_START = 5.593
# The column of the quantities becomes wider if a long number needs it.
QUANTITY_SPACE = 0.7
# The column of the descriptions reaches this much further right than its header tells.
HEADER_PADDING = 0.97
# From the end of the header of the unit prices to the end of the prices.
UNIT_PRICE_SPACE = 0.489


class Item(NamedTuple):
    """The cells of an item. The description may be empty in its first line."""

    quantity: Text
    unit_price: Amount
    total: Amount
    descriptions: list[Text]


class Table:
    """The places of the columns."""

    def __init__(self, frame: Frame, header: Text) -> None:
        """Takes the header."""
        self.frame = frame
        self.gap = NARROWEST_GAP * frame.unit
        self.description = header.cells[1]
        self.unit_price_end = header.cells[2].right + UNIT_PRICE_SPACE * frame.unit

    def cut_item(self, line: Text) -> Item | None:
        """Cuts the first line of an item, which has all three numbers."""
        total = cut_amount(self.frame, line, self.frame.place(END))
        if total is None:
            return None
        unit_price = cut_amount(self.frame, total.before, self.unit_price_end)
        if unit_price is None:
            return None
        quantity = unit_price.before.search(QUANTITY)
        if quantity is None or not self.frame.is_text(quantity, BLOCK):
            return None
        description = unit_price.before.within(left=quantity.right)
        return Item(quantity, unit_price, total, [description])

    def drop_doubtful_lines(self, items: Sequence[Item]) -> None:
        """Leaves out what follows a page break, unless the line before it had no space for the next word."""
        lines = [line for item in items for line in item.descriptions if line]
        if not lines:
            return
        width = max(map(self.frame.measure_width, lines))
        width = max(width, self._measure_descriptions(items))
        for item in items:
            for place, pair in enumerate(pairwise(item.descriptions), start=1):
                if not self._continues(*pair, width):
                    del item.descriptions[place:]  # noqa: WPS420 -- the rest are leftovers
                    break

    def has_clear_columns(self, items: Sequence[Item]) -> bool:
        """Tells whether each column ends before the next one starts, and all descriptions start at the same place."""
        total_start = min(item.total.text.left for item in items)
        if self.unit_price_end + self.gap > total_start:
            return False
        start = self._find_description_start(items)
        unit_price_start = min(item.unit_price.text.left for item in items)
        end = unit_price_start - self.gap
        for item in items:
            lines = filter(None, item.descriptions)
            if not all(self._is_description(line, start, end) for line in lines):
                return False
        return True

    def _is_description(self, line: Text, start: float, end: float) -> bool:
        if line.right > end or has_label(line):
            return False
        is_aligned = self.frame.is_same(line.left, start)
        return is_aligned and self.frame.is_single(line)

    def _continues(self, before: Text, after: Text, width: float) -> bool:
        if before.page == after.page:
            return True
        return self.frame.is_wrapped(before, after, width)

    def _measure_descriptions(self, items: Sequence[Item]) -> float:
        """Measures the column, in whose middle its header stands."""
        start = self._find_description_start(items)
        before = self.description.left - start
        after = self.description.right - start
        return (before + after) / self.frame.unit + HEADER_PADDING

    def _find_description_start(self, items: Sequence[Item]) -> float:
        quantity_end = max(item.quantity.right for item in items)
        pushed_start = quantity_end + QUANTITY_SPACE * self.frame.unit
        return max(self.frame.place(DESCRIPTION_START), pushed_start)


def claim_header(labels: Labels, header: Text) -> None:
    """Claims the labels of the columns."""
    pairs = zip(header.cells, COLUMNS, strict=True)
    are_accepted = [labels.claim(*pair) for pair in pairs]
    if not all(are_accepted):
        message = "The header of the table is not as expected"
        raise SchemaError(message)
