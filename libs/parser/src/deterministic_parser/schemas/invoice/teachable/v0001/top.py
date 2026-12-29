"""Reads what is above the table: the contact beside the addresses, and the order beside the payment."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.teachable.v0001.flow import (
    PART_DISTANCE,
    count_breaks,
    find_first,
    find_start,
    is_between,
    starts_with,
    take_run,
)
from deterministic_parser.schemas.invoice.teachable.v0001.labels import (
    ADDRESSES,
    BILLING,
    CONTACT,
    DATES,
    DELIVERY,
    INVOICE_NUMBER,
    ORDER,
    PAYMENT,
    TOP_LABELS,
    has_label,
)
from deterministic_parser.schemas.invoice.teachable.v0001.party import read_contact, read_party
from deterministic_parser.schemas.spacing import measure_distance

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.teachable.v0001.frame import Frame

    IsSize = Callable[[Text], bool]

DATE = re.compile("(?P<day>[0-9]{2}) (?P<month>[A-Z][a-z]{2}) (?P<year>[0-9]{4})")
# From the last line of the billing address to the label of the delivery address.
DELIVERY_DISTANCE = (1.9, 2.4)

Lines = list["Text"]


class Part(NamedTuple):
    """A part of the receipt with two columns."""

    left: Lines
    right: Lines

    def has_label(self, left: Sequence[Label], right: Sequence[Label]) -> bool:
        """Tells whether one of the columns starts with one of its labels."""
        return _has_label(self.left, left) or _has_label(self.right, right)


class Top(NamedTuple):
    """The lines above the table."""

    school: Lines
    heading: Lines
    parts: list[Part]


def split_top(frame: Frame, lines: Sequence[Text]) -> Top:
    """Separates the parts of the receipt. The name of the school and the heading are in the middle."""
    groups: list[Lines] = []
    for line in lines:
        last = groups[-1] if groups else []
        if last and _is_same_part(frame, last[-1], line):
            last.append(line)
        else:
            groups.append([line])
    school = _take_centred(frame, groups, frame.is_usual)
    heading = _take_centred(frame, groups, frame.is_large)
    parts = [_split_columns(frame, group) for group in groups]
    return Top(school, heading, parts)


def read_parts(document: Document, frame: Frame, parts: Sequence[Part]) -> None:
    """Reads the contact with the addresses, and then the order with the payment. Either can be missing."""
    waiting = list(parts)
    if waiting and waiting[0].has_label((CONTACT,), ADDRESSES):
        people = waiting.pop(0)
        _read_contact(document, frame, people.left)
        _read_addresses(document, frame, people.right)
    if waiting and waiting[0].has_label(ORDER, (PAYMENT,)):
        order = waiting.pop(0)
        _read_order(document, frame, take_run(frame, order.left))
        _read_payment(document, frame, take_run(frame, order.right))


def _has_label(column: Sequence[Text], labels: Sequence[Label]) -> bool:
    return bool(column) and starts_with(column[0], labels)


def _is_same_part(frame: Frame, before: Text, line: Text) -> bool:
    if frame.is_large(before) != frame.is_large(line):
        return False
    if before.page == line.page:
        return measure_distance(before, line) < PART_DISTANCE
    # The part goes on at the next page, unless its first line has a label.
    columns = _split_columns(frame, [line])
    return not columns.has_label(TOP_LABELS, (*ADDRESSES, PAYMENT))


def _take_centred(frame: Frame, groups: list[Lines], has_size: IsSize) -> Lines:
    """Takes the first group away if it is in the middle and has a certain size."""
    first = groups[0] if groups else []
    centred = list(filter(frame.is_centred, first))
    fitting = list(filter(has_size, centred))
    return groups.pop(0) if fitting and fitting == first else []


def _split_columns(frame: Frame, lines: Sequence[Text]) -> Part:
    """Separates the columns. A column starts on the first line, or it is no column."""
    pairs = [frame.split(line, frame.second) for line in lines]
    left = [first for first, _ in pairs if first]
    right = [second for _, second in pairs if second]
    first_left, first_right = pairs[0]
    return Part(left if first_left else [], right if first_right else [])


def _read_contact(document: Document, frame: Frame, column: Sequence[Text]) -> None:
    lines = take_run(frame, column)
    if lines and document.label(lines[0], CONTACT):
        read_contact(document, frame, lines[1:])


def _read_addresses(document: Document, frame: Frame, column: Sequence[Text]) -> None:
    """Reads the billing address and the delivery address below it. Either can be missing."""
    first = take_run(frame, column)
    if first and document.label(first[0], BILLING):
        read_party(document, frame, "buyer", first[1:])
        below = take_run(frame, column[len(first) :])
        before = first[-1]
        first = below if _is_delivery(before, below) else []
    label, *address = first or (None,)
    is_delivery = label is not None and DELIVERY.is_known(label.text)
    if is_delivery and read_free_text(document, "delivery_address", address, clear=TOP_LABELS):
        document.label(label, DELIVERY)


def _is_delivery(before: Text, lines: Sequence[Text]) -> bool:
    """Tells whether lines are at the place of the delivery address."""
    distance = measure_distance(before, lines[0]) if lines else 0
    return is_between(distance, DELIVERY_DISTANCE)


def _read_order(document: Document, frame: Frame, lines: Lines) -> None:
    end = find_first(lines, *DATES)
    if end:
        _read_number(document, frame, lines[:end])
    below = lines[end:]
    for name, label in zip(("purchase_date", "issue_date"), DATES, strict=True):
        found = find_start(below[0], label) if below else None
        if found:
            document.label(found, label)
            day = below.pop(0).within(left=found.right)
            document.data.read(name, day, convert=_parse_date)


def _read_number(document: Document, frame: Frame, lines: Lines) -> None:
    """Reads the number, which has no space but can be broken into several lines."""
    label = find_start(lines[0], INVOICE_NUMBER)
    if label is None or count_breaks(frame, lines, frame.first_end):
        return
    first, *others = lines
    printed = [first.within(left=label.right), *others]
    if not any(" " in text.text for text in printed):
        document.label(label, INVOICE_NUMBER)
        document.data.read("invoice_number", *printed)


def _read_payment(document: Document, frame: Frame, lines: Lines) -> None:
    """Reads the way of payment and the name of the payer. A third text would be something else."""
    label, *texts = lines or (None,)
    is_certain = count_breaks(frame, texts, frame.right) <= 1
    if is_certain and not has_label(texts) and document.label(label, PAYMENT):
        document.data.read("payment_method", *texts)


def _parse_date(text: str) -> date | None:
    """Understands a date such as `09 Mar 2027`."""
    return make_date(DATE.fullmatch(text))
