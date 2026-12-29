"""Reads what is above the table, and the number and the date beside it."""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import (
    WRAPPED,
    Distance,
    is_at,
    take_block,
    take_run,
)
from deterministic_parser.schemas.invoice.wise_classic.v0001.dates import parse_date

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.wise_classic.v0001.header import Header
    from deterministic_parser.schemas.invoice.wise_classic.v0001.pages import Parts

TITLE = Label("title", "Invoice")
BUYER = Label("buyer", "BILLED TO")
INVOICE_NUMBER = Label("invoice number", "INVOICE NUMBER")
ISSUE_DATE = Label("issue date", "DATE OF ISSUE")
TOP_LABELS = (TITLE, BUYER, INVOICE_NUMBER, ISSUE_DATE)
# The two columns below the name.
SELLER_FIELDS = ("seller_address", "seller_contact")
# Those of the number and the date.
DETAIL_COUNT = 2

NAME_LINE = (3.36, 0.15)
BELOW_NAME = (3.16, 0.18)
ADDRESS_LINE = (1.62, 0.14)
# From the first line of the address to the label of the buyer, unless the address or the contacts take more space.
USUAL_HEIGHT = (7.28, 0.2)
# The same from the name, if there is neither.
NAME_HEIGHT = (10.46, 0.25)
BUYER_DISTANCES = ((1.55, 0.17), ADDRESS_LINE)
BELOW_TITLE = (3.53, 0.17)
DETAIL_DISTANCES = ((1.83, 0.17), WRAPPED)
# To the label of the date, from the label of an empty number or from the last line of the number.
BETWEEN_LABELS = (5.4, 0.17)
ABOVE_DATE = (3.76, 0.35)


class Block(NamedTuple):
    """A label and the lines below it."""

    label: Text
    lines: Sequence[Text]


def read_top(
    document: Document,
    frame: Frame,
    header: Header,
    parts: Parts,
    *,
    is_foreign: bool,
) -> None:
    """Reads the lines above the table and those beside it.

    The user types the seller and the buyer, and samples have lines such as "Phone: 17" and even labels of the layout
    there. So neither is a reason for a doubt, as it is for `read_free_text`.
    """
    beside = parts.table[0]
    sides = [line.cut_before(header.left)[0] for line in beside]
    details = frame.take_aligned(sides, frame.left)
    number, day = _find_details(frame, header.title, details)
    buyer = _find_buyer(frame, parts.above)
    if not parts.above:
        # The layout prints the label of the buyer in any case, also without a seller and a buyer.
        message = "There is nothing above the table, so the first page may be missing."
        document.warn("part_missing", message, header.page)
    _claim_label(document, header.title, TITLE, is_foreign=is_foreign)
    if buyer:
        _read_seller(document, frame, parts.above, buyer.label)
        if _claim_label(document, buyer.label, BUYER, is_foreign=is_foreign):
            document.data.read("buyer", *buyer.lines)
    if number and _claim_label(document, number.label, INVOICE_NUMBER, is_foreign=is_foreign):
        document.data.read("invoice_number", *number.lines)
    if day and _claim_label(document, day.label, ISSUE_DATE, is_foreign=is_foreign):
        document.data.read("issue_date", *day.lines, convert=parse_date)


def _claim_label(
    document: Document,
    text: Text,
    label: Label,
    *,
    is_foreign: bool,
) -> bool:
    """Claims a label. Another wording would change the meaning, such as "Ship to" or "Due date".

    So an unknown one is only accepted in a document in another language, in which no label at all is known.
    """
    return document.label_by_place(text, label) if is_foreign else document.label(text, label)


def _find_details(
    frame: Frame,
    title: Text,
    column: Sequence[Text],
) -> tuple[Block | None, Block | None]:
    """Finds the number and the date. Their labels are the only small texts below the title."""
    below = [line for line in column if line.top > title.bottom]
    labels = list(filter(frame.is_small, below))
    is_label_first = below[:1] == labels[:1]
    if not is_label_first or len(labels) != DETAIL_COUNT:
        return None, None
    end = below.index(labels[1])
    number = _take_detail(frame, below[:end])
    day = _take_detail(frame, below[end:])
    if not is_at(frame.measure(title, number.label), BELOW_TITLE):
        return None, None
    # A longer number moves the date. If the date has not moved, the last line is no part of the number.
    last, distance = number.label, BETWEEN_LABELS
    if number.lines:
        last, distance = number.lines[-1], ABOVE_DATE
    is_near = is_at(frame.measure(last, day.label), distance)
    return (number, day) if is_near else (None, None)


def _take_detail(frame: Frame, lines: Sequence[Text]) -> Block:
    label, *others = lines
    usual = list(takewhile(frame.is_usual, others))
    return Block(label, take_block(frame, label, usual, DETAIL_DISTANCES))


def _find_buyer(frame: Frame, lines: Sequence[Text]) -> Block | None:
    """Finds the buyer. The label is the only small text above the table, if not a single one has the known wording."""
    sides = [line.cut_before(frame.middle)[0] for line in lines]
    column = frame.take_aligned(sides, frame.left)
    labels = [line for line in column if frame.is_small(line)]
    known = [label for label in labels if BUYER.is_known(label.text)]
    possible = known or labels
    if len(possible) != 1:
        return None
    label = possible[0]
    below = column[column.index(label) + 1 :]
    usual = list(takewhile(frame.is_usual, below))
    return Block(label, take_block(frame, label, usual, BUYER_DISTANCES))


def _read_seller(
    document: Document,
    frame: Frame,
    lines: Sequence[Text],
    buyer: Text,
) -> None:
    """Reads the name, which can be as wide as the page, and below it the address with the contacts beside it."""
    above = [line for line in lines if _is_above(line, buyer)]
    large = list(takewhile(frame.is_large, above))
    name = take_run(frame, frame.take_aligned(large, frame.left), NAME_LINE)
    is_at_its_place = _is_above_buyer(frame, name, buyer, NAME_HEIGHT)
    for place, field in enumerate(SELLER_FIELDS):
        block = _take_rows(frame, above[len(large) :], place)
        if _is_below_name(frame, name, block, buyer):
            document.data.read(field, *block)
            is_at_its_place = True
    # The name is only known by its place above the other texts.
    if is_at_its_place:
        document.data.read("seller_name", *name)


def _take_rows(frame: Frame, lines: Sequence[Text], place: int) -> list[Text]:
    """Takes the text in the first or the second column below the name."""
    left = (frame.left, frame.middle)[place]
    column = [line.cut_before(frame.middle)[place] for line in lines]
    usual = list(filter(frame.is_usual, frame.take_aligned(column, left)))
    return take_run(frame, usual, ADDRESS_LINE)


def _is_above(line: Text, label: Text) -> bool:
    return line.page == label.page and line.top < label.top


def _is_above_buyer(
    frame: Frame,
    block: Sequence[Text],
    buyer: Text,
    height: Distance,
) -> bool:
    if not block:
        return False
    distance = frame.measure(block[-1], buyer)
    return is_at(distance, height)


def _is_below_name(
    frame: Frame,
    name: Sequence[Text],
    block: Sequence[Text],
    buyer: Text,
) -> bool:
    """Tells whether a block is where the address and the contacts start. Without a name, only a short one is sure."""
    if name and block:
        last, first = name[-1], block[0]
        return is_at(frame.measure(last, first), BELOW_NAME)
    return _is_above_buyer(frame, block[:1], buyer, USUAL_HEIGHT)
