"""Reads the five columns below the title: the buyer, the date, two numbers and the payment method."""

import re
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001 import labels
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.columns import (
    SMALL_MOVE,
    find_form,
    is_clear,
    split_columns,
)
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import TOLERANCE
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.wrapping import (
    is_broken,
    is_one_word,
    is_wrapped,
    join_lines,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.columns import Column, Form
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.parts import Parts

DATE_FORM = re.compile("(?P<month>[A-Z][a-z]{2}) (?P<day>[0-9]{1,2}), (?P<year>[0-9]{4})")
CARD_NUMBER = "(?<=^- )[0-9]{4}$"
# A number is no part of a payment method: it may belong to a card, or be a text that stands beside the method.
SEPARATE_NUMBER = re.compile(r"(?:^|\s|-)[0-9]+(?=\s|$)")
WORD = re.compile(r"\w+")
# What happened to the payment, and not how it was made.
STATES = frozenset(("paid", "unpaid", "refunded", "pending", "failed", "declined", "cancelled", "canceled"))
# All lengths are in points at the usual scale.
# From the last line of the paid amount to the labels.
AMOUNT_TO_LABELS = (60.8, 62.3)
# This space stays free at the right of a column.
COLUMN_SPACE = 4.5
# The payment method starts at one of these places in its column, and the number of a card behind the picture of it.
METHOD_MOVES = (0, SMALL_MOVE)
CARD_MOVE = 24
SMALL_TOLERANCE = 0.5
NUMBERS: Mapping[Label, str] = MappingProxyType(
    {labels.INVOICE_NUMBER: "invoice_number", labels.TRANSACTION: "transaction_number"},
)


class Details(NamedTuple):
    """What the next part of the receipt has to know."""

    last_line: Text
    form: Form


def read_details(document: Document, parts: Parts) -> Details | None:
    """Reads the columns, whose labels disappear when they are empty."""
    frame, lines = parts.frame, parts.details
    if not lines or not parts.paid:
        return None
    columns = split_columns(frame, lines)
    form = find_form(frame, columns)
    above, below = parts.paid[-1], lines[0]
    is_near = frame.follows(above, below, *AMOUNT_TO_LABELS)
    if form is None or not is_near:
        return None
    for column, label in zip(columns, labels.DETAILS, strict=True):
        if is_clear(frame, column, form) and label.is_known(column.label.text):
            _read_column(document, frame, column, label)
    return Details(lines[-1], form)


def _read_column(document: Document, frame: Frame, column: Column, label: Label) -> None:
    if label == labels.PAYMENT:
        _read_payment(document, frame, column)
        return
    if not frame.start_at(column.lines, column.label.left):
        return
    if label == labels.BUYER:
        _read_buyer(document, column)
    elif label == labels.DATE:
        if document.data.read("issue_date", *column.lines, convert=_parse_date):
            document.label(column.label, label)
    elif _is_number(frame, column.lines):
        document.label(column.label, label)
        document.data.read(NUMBERS[label], *column.lines)


def _read_buyer(document: Document, column: Column) -> None:
    if any(map(labels.has_label_inside, column.lines)):
        return
    document.label(column.label, labels.BUYER)
    document.data.read("buyer", *column.lines)
    labels.warn_about_labels(document, *column.lines)


def _is_number(frame: Frame, lines: Lines) -> bool:
    """Tells whether the lines are a number, which is broken only where the column ends."""
    column_width = frame.width / len(labels.DETAILS)
    return labels.is_number(lines) and is_one_word(frame, lines, column_width - COLUMN_SPACE)


def _is_one_text(frame: Frame, lines: Lines, width: float) -> bool:
    """Tells whether each line had no space for the start of the next one."""
    for before, after in pairwise(lines):
        has_words = " " in before.text or " " in after.text
        is_whole = has_words or before.text.endswith("-")
        fits_not = is_wrapped if is_whole else is_broken
        if not fits_not(frame, before, after, width):
            return False
    return True


def _read_payment(document: Document, frame: Frame, column: Column) -> None:
    """Reads the payment method, or the last digits of a card, whose brand is a picture."""
    label, lines = column
    first = lines[0]
    move = (first.left - label.left) / frame.unit
    digits = first.search(CARD_NUMBER) if len(lines) == 1 else None
    if digits and abs(move - CARD_MOVE) <= TOLERANCE:
        document.label(label, labels.PAYMENT)
        document.fixed_text(first.leave_out(digits), "-")
        document.data.read("card_last_digits", digits)
        message = "The brand of the card is a picture, so it is not in the data."
        document.warn("card_brand_is_a_picture", message, first.page)
    elif _is_method(frame, column, move):
        document.label(label, labels.PAYMENT)
        document.data.read("payment_method", *lines)


def _is_method(frame: Frame, column: Column, move: float) -> bool:
    label, lines = column
    distance = min(abs(move - usual) for usual in METHOD_MOVES)
    if distance > SMALL_TOLERANCE or any(map(labels.has_any_label, lines)):
        return False
    text = join_lines(lines).casefold()
    has_state = not STATES.isdisjoint(WORD.findall(text))
    if has_state or SEPARATE_NUMBER.search(text):
        return False
    is_aligned = frame.start_at(lines, lines[0].left)
    width = (frame.right - label.left) / frame.unit
    return is_aligned and _is_one_text(frame, lines, width)


def _parse_date(text: str) -> date | None:
    """Understands the only form of the layout: `Mar 9, 2027`."""
    return make_date(DATE_FORM.fullmatch(text))
