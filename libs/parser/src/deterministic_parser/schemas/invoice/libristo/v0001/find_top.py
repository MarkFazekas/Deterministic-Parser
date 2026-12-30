"""Finds the title, the number, the dates and the parties at the top of the first page."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.claims import Labelled, split_label
from deterministic_parser.schemas.invoice.libristo.v0001.frame import (
    LEFT,
    RIGHT,
    USUAL,
    find_kind,
    find_left,
    is_at_height,
    is_between,
    is_text,
)
from deterministic_parser.schemas.invoice.libristo.v0001.parties import find_buyer, find_seller

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.parties import Buyer, Seller

NUMBER = 22.5
NUMBER_TOP = 63.3
# That of an order, and that of an invoice, which has one more line above it.
SELLER_TOPS = (90.4, 106.8)
# From the label of the seller to the lines at the right.
TO_ORDER_NUMBER = -11.2
TO_SUPPLY_DATE = 8.2
# A label without a value has a space behind it, which is not drawn.
TO_RIGHT = (-1, 2.2)


class Top(NamedTuple):
    """What stands above the packing line. A part that is not found is nothing."""

    title: Text | None
    number: Text | None
    order_number: Labelled | None = None
    issue_date: Labelled | None = None
    supply_date: Labelled | None = None
    seller: Seller | None = None
    buyer: Buyer | None = None

    def list_labels(self) -> Iterator[Text | None]:
        """Lists the texts that may be labels."""
        yield self.title
        for field in filter(None, (self.order_number, self.issue_date, self.supply_date)):
            yield field.label
        if self.seller:
            yield self.seller.party.label
            yield from (number.label for number in self.seller.party.numbers)
        if self.buyer:
            yield self.buyer.label
            yield self.buyer.delivery_label
        if self.buyer and self.buyer.party:
            yield from (number.label for number in self.buyer.party.numbers)


def find_top(page: Text, bottom: float) -> Top:
    """Finds the parts by their places. The page ends for them at the packing line."""
    upper = page.within(bottom=bottom)
    cells = upper.cells
    top = Top(find_kind(page), _find_at_right(cells, NUMBER_TOP, NUMBER))
    labels = [find_left(cells, LEFT, place) for place in SELLER_TOPS]
    for label in filter(None, labels):
        buyer = find_buyer(upper, label.top)
        return top._replace(
            order_number=split_label(_find_at_right(cells, label.top + TO_ORDER_NUMBER)),
            issue_date=split_label(_find_at_right(cells, label.top)),
            supply_date=split_label(_find_at_right(cells, label.top + TO_SUPPLY_DATE)),
            seller=find_seller(upper, label, buyer.label.top if buyer else bottom),
            buyer=buyer,
        )
    return top


def _find_at_right(cells: Iterable[Text], top: float, size: float = USUAL) -> Text | None:
    """Finds a text at the right edge."""
    for cell in cells:
        is_at_edge = is_between(RIGHT - cell.right, TO_RIGHT)
        if is_at_edge and is_text(cell, size) and is_at_height(cell, top):
            return cell
    return None
