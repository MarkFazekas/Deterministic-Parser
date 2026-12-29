"""Reads what is above the table: the title, the seller, the buyer, and the number and the date beside it."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import MONTHS, make_date
from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import (
    DETAILS_LEFT,
    LINE,
    NAME_SIZE,
    USUAL_SIZE,
)
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.labels import (
    BUYER,
    CLEAR_LABELS,
    PAYMENT_DATE,
    RECEIPT_NUMBER,
    TITLE,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import Frame

    Lines = Sequence[Text]

# From the top of one line to the top of the next.
TITLE_TO_NAME = 66.18
NAME_TO_DETAILS = 18.92
# The labels below the last line of the seller, which are never nearer to the title than this.
SELLER_TO_LABELS = 33
NAME_TO_LABELS = 36.92
TITLE_TO_LABELS = 178.85
# The label of the buyer stands a little lower than the one beside it.
BUYER_MOVE = 3
NUMBER_TO_DATE = 27
LAST_TO_TABLE = 28.5
LABELS_TO_TABLE = 16.5
DATE = re.compile(rf"(?P<month>{'|'.join(MONTHS)}) (?P<day>[1-9][0-9]?), (?P<year>[0-9]{{4}})")
# A number is never a date, such as "03/04/2031".
NUMBER = re.compile(r"(?![0-9]+([./-])[0-9]+\1[0-9]+$)(?=.*[0-9])[^\s:]+")
# No line ends this far before the edge if a number goes on below it, in units of the font size.
LETTER = 0.7


class Header(NamedTuple):
    """The parts that are at their places; each of them can be missing."""

    seller_name: Lines
    seller_details: Lines
    # Each of these starts with its label.
    buyer: Lines
    number: Lines
    date: Lines
    # Where the labels would start.
    top: float

    def find_table_top(self, frame: Frame) -> float:
        """Returns the place at which the table starts if it is on the first page."""
        blocks = filter(None, (self.buyer, self.number, self.date))
        lasts = [block[-1].top for block in blocks]
        if lasts:
            return max(lasts) + LAST_TO_TABLE * frame.unit
        return self.top + LABELS_TO_TABLE * frame.unit


def find_header(frame: Frame, title: Text, lines: Lines) -> Header:
    """Finds the parts in the lines below the title and above the table."""
    at_right = [line for line in lines if frame.is_near(line.right, frame.right)]
    name = frame.take_run(title, at_right, TITLE_TO_NAME, NAME_SIZE)
    details: list[Text] = []
    if name:
        others = at_right[len(name) :]
        details = frame.take_run(name[-1], others, NAME_TO_DETAILS)
    seller = (*name, *details)
    top = _find_top(frame, title, name, details)
    rest = [line for line in lines if line not in seller]
    at_left, beside = _split_columns(frame, rest)
    buyer = _take_block(frame, at_left, top + BUYER_MOVE * frame.unit)
    return Header(name, details, buyer, *_split_blocks(frame, beside, top), top)


def read_header(document: Document, frame: Frame, title: Text, header: Header) -> None:
    """Reads the parts."""
    if document.label(title, TITLE):
        document.data.derive("kind", "receipt")
    _read_text(document, "seller_name", header.seller_name)
    _read_text(document, "seller_details", header.seller_details)
    label, *buyer = header.buyer or (None,)
    if _read_text(document, "buyer", buyer):
        document.label(label, BUYER)
    label, *number = header.number or (None,)
    if _is_number(frame, number) and document.label(label, RECEIPT_NUMBER):
        document.data.read("receipt_number", *number)
    label, *day = header.date or (None,)
    if len(day) == 1 and document.label(label, PAYMENT_DATE):
        document.data.read("payment_date", *day, convert=_parse_date)


def _read_text(document: Document, name: str, lines: Lines) -> bool:
    return bool(lines) and read_free_text(document, name, lines, clear=CLEAR_LABELS)


def _find_top(frame: Frame, title: Text, name: Lines, details: Lines) -> float:
    """Returns the place of the labels below the seller, which needs some space even if it is short."""
    tops = [title.top + TITLE_TO_LABELS * frame.unit]
    tops += [line.top + SELLER_TO_LABELS * frame.unit for line in details]
    tops += [line.top + NAME_TO_LABELS * frame.unit for line in name]
    return max(tops)


def _split_columns(frame: Frame, lines: Lines) -> tuple[Lines, Lines]:
    """Splits the lines into the buyer and what is beside it. A text that crosses the edge is in neither."""
    edge = frame.place(DETAILS_LEFT)
    buyer = []
    beside = []
    for line in lines:
        left, right = line.cut_before(edge)
        if left and frame.is_near(left.left, frame.left):
            buyer.append(left)
        if right and frame.is_near(right.left, edge):
            beside.append(right)
    return buyer, beside


def _split_blocks(frame: Frame, lines: Lines, top: float) -> tuple[Lines, Lines]:
    """Splits the lines beside the buyer into the number and the date below it."""
    block = _take_block(frame, lines, top)
    if not block or not RECEIPT_NUMBER.is_known(block[0].text):
        return (), block
    below = block[-1].top + NUMBER_TO_DATE * frame.unit
    others = lines[len(block) :]
    return block, _take_block(frame, others, below)


def _take_block(frame: Frame, lines: Lines, top: float) -> Lines:
    """Takes a label at its place, and the lines below it."""
    if not lines or not frame.is_near(lines[0].top, top):
        return ()
    label, *others = lines
    if not frame.is_text(label):
        return ()
    return (label, *frame.take_run(label, others, LINE))


def _is_number(frame: Frame, lines: Lines) -> bool:
    """Tells whether the lines have the form of a number, which goes on only where a line has no space for it."""
    texts = [line.text for line in lines]
    fullest = frame.right - LETTER * USUAL_SIZE * frame.unit
    wrapped = lines[:-1]
    is_full = all(line.right > fullest for line in wrapped)
    return is_full and NUMBER.fullmatch("".join(texts)) is not None


def _parse_date(text: str) -> date | None:
    return make_date(DATE.fullmatch(text))
