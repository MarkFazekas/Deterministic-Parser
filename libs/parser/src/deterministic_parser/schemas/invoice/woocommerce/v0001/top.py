"""Finds the parts above the table: the seller, the title, and below it the buyer beside the details of the order.

All distances are fixed, and the longer one of the two columns moves the table. So a line that does not belong to a text
is noticed, unless it is where the next line of the shorter column would be.
"""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import is_rounded
from deterministic_parser.schemas.invoice.woocommerce.v0001.title import find_title

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame, Lines

# From the left edge of the table.
SELLER_PLACE = 286.5
BUYER_PLACE = -2.7
LABEL_PLACE = 287.2
VALUE_PLACE = 382.9
# From the top of the page to the seller.
PAGE_START = 33.4
# From the top of one line to the top of the next. A logo that is higher than the seller moves the title down.
SELLER_TO_TITLE = 43.5
TITLE_TO_BUYER = 33.5
TITLE_TO_DETAILS = 34.2
TITLE_TO_HEADER = 67.2
COLUMN_TO_HEADER = 47.25
ROW = 15


class Detail(NamedTuple):
    """A label with the lines of its value."""

    label: Text
    lines: list[Text]


class Top(NamedTuple):
    """The texts above the table; those that are not there are empty."""

    seller: Lines
    title: Text
    buyer: Lines
    details: tuple[Detail, ...]


def find_top(frame: Frame, header: Text, page: Text) -> Top | None:
    """Finds the texts, if all of them are at their places."""
    above = page.within(bottom=header.top)
    title = find_title(frame, above)
    if title is None:
        return None
    seller = above.within(bottom=title.top)
    below = above.within(top=title.bottom)
    left, right = below.cut_before(frame.place(LABEL_PLACE))
    details = _find_details(frame, right)
    if details is None:
        return None
    top = Top(seller.lines, title, left.lines, details)
    is_clear = _is_seller(frame, top) and _is_buyer(frame, top)
    are_clear = is_clear and _are_details(frame, top)
    return top if are_clear and _ends_at_the_table(frame, header, top) else None


def _find_details(frame: Frame, column: Text) -> tuple[Detail, ...] | None:
    """Splits the lines into labels and values; a line without a label goes on with the value above it."""
    details: list[Detail] = []
    value_place = frame.place(VALUE_PLACE)
    for line in column.lines:
        label, printed = line.cut_before(value_place)
        if label:
            details.append(Detail(label, []))
        if not details or not frame.is_text(printed, value_place):
            return None
        details[-1].lines.append(printed)
    return tuple(details)


def _is_seller(frame: Frame, top: Top) -> bool:
    if not top.seller:
        return True
    distance = frame.measure(top.seller[-1], top.title)
    is_first = frame.starts_page(top.seller[0], PAGE_START)
    is_block = frame.is_block(top.seller, frame.place(SELLER_PLACE))
    return is_first and is_block and distance >= SELLER_TO_TITLE


def _is_buyer(frame: Frame, top: Top) -> bool:
    if not top.buyer:
        return True
    is_below = frame.follows(top.title, top.buyer[0], TITLE_TO_BUYER)
    return is_below and frame.is_block(top.buyer, frame.place(BUYER_PLACE))


def _are_details(frame: Frame, top: Top) -> bool:
    if not top.details:
        return True
    place = frame.place(LABEL_PLACE)
    rows = [_is_detail(frame, detail, place) for detail in top.details]
    distances = [_is_next_row(frame, *pair) for pair in pairwise(top.details)]
    first = top.details[0].lines[0]
    is_below = frame.follows(top.title, first, TITLE_TO_DETAILS)
    return is_below and all(rows) and all(distances)


def _is_next_row(frame: Frame, above: Detail, below: Detail) -> bool:
    first = below.lines[0]
    return frame.follows(above.lines[-1], first, ROW)


def _is_detail(frame: Frame, detail: Detail, place: float) -> bool:
    return frame.is_text(detail.label, place) and frame.are_lines(detail.lines)


def _ends_at_the_table(frame: Frame, header: Text, top: Top) -> bool:
    """Tells whether the table starts where the longer column lets it start."""
    lasts = list(top.buyer[-1:])
    if top.details:
        lasts.append(top.details[-1].lines[-1])
    if not lasts:
        return frame.follows(top.title, header, TITLE_TO_HEADER)
    distance = min(frame.measure(last, header) for last in lasts)
    return is_rounded(distance - COLUMN_TO_HEADER)
