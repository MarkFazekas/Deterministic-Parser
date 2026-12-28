"""Reads the columns above the headline: the seller, the buyer and the place of delivery."""

from itertools import product
from typing import TYPE_CHECKING

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.stripe.v0001.columns import split_columns
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE, USUAL
from deterministic_parser.schemas.invoice.stripe.v0001.labelled_lines import is_label, looks_labelled, warn_about
from deterministic_parser.schemas.invoice.stripe.v0001.labels import BILL_TO, SHIP_TO
from deterministic_parser.schemas.invoice.stripe.v0001.seller import SellerFinder, read_seller

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.columns import Column
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame, Top

# In units of the usual font size, from the left edge.
BUYER_STARTS = (24.53, 30.67)
DELIVERY_START = 42.93
# From the top of one line to the top of the next.
NAME_GAP = 1.83
CLEARLY_LARGER = 1.7
TO_HEADLINE = (4.04, 4.37)


def find_buyer_label(frame: Frame, lines: Sequence[Text]) -> Text:
    """Finds the label of the buyer, whose line is the first one of the parties."""
    for line, start in product(lines, BUYER_STARTS):
        cells = [cell for cell in line.cells if BILL_TO.is_known(cell.text)]
        found = [cell for cell in cells if frame.is_text(cell, USUAL, start)]
        if found:
            return found[0]
    message = "The label of the buyer is missing"
    raise SchemaError(message)


def read_parties(document: Document, top: Top, area: Text, label: Text, brand: str) -> None:
    """Reads the columns, if the longest one ends right above the headline, as it always does."""
    frame = top.frame
    document.label(label, BILL_TO)
    labels = [label, *_find_delivery_labels(frame, area, label)]
    for delivery_label in labels[1:]:
        document.label(delivery_label, SHIP_TO)
    parties = area.within(top=label.top - frame.unit / 2)
    seller, *others = split_columns(frame, parties, labels)
    if not _ends_above(top, label, [seller, *others]):
        return
    if seller.lines and frame.follows(label, seller.lines[0], 0):
        has_name_gap = _has_name_gap(frame, label, others[0])
        finder = SellerFinder(frame, seller, has_name_gap=has_name_gap)
        read_seller(document, finder, brand)
    for name, column in zip(("buyer", "ship_to"), others, strict=False):
        if _is_below(frame, label, column) and column.is_block(frame):
            _read_party(document, name, column.lines)


def _read_party(document: Document, name: str, lines: Sequence[Text]) -> None:
    """Reads a name and an address, unless a line is nothing but a label, which has to belong to something else."""
    if not any(map(is_label, lines)):
        document.data.read(name, *lines)
        warn_about(document, filter(looks_labelled, lines))


def _ends_above(top: Top, label: Text, columns: Sequence[Column]) -> bool:
    last_lines = [column.lines[-1] for column in columns if column.lines]
    lowest = label
    for line in last_lines:
        lowest = line if line.top > lowest.top else lowest
    return top.frame.follows(lowest, top.headline, *TO_HEADLINE)


def _is_below(frame: Frame, label: Text, column: Column) -> bool:
    first = next(iter(column.lines), None)
    return first is not None and frame.follows(label, first, LINE, NAME_GAP)


def _has_name_gap(frame: Frame, label: Text, buyer: Column) -> bool | None:
    """Tells whether a space is below the label of the buyer. Without a buyer, nobody knows."""
    if not buyer.lines:
        return None
    return frame.measure(label, buyer.lines[0]) > CLEARLY_LARGER


def _find_delivery_labels(frame: Frame, area: Text, label: Text) -> list[Text]:
    """Finds the label of the place of delivery beside that of the buyer, if there is one."""
    below = area.within(left=label.right, top=label.top)
    beside = below.within(bottom=label.bottom)
    cells = [cell for cell in beside.cells if SHIP_TO.is_known(cell.text)]
    return [cell for cell in cells if frame.is_text(cell, USUAL, DELIVERY_START)]
