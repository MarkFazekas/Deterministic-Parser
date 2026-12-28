"""Reads what is above the table: the seller, the buyer, the title and the numbers of the document."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.digistore24.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import (
    LINE,
    SELLER,
    SELLER_START,
    SMALL,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame

TITLE = Label("title", "Tax Invoice", "Credit note due to cancellation")
KINDS = (
    ("invoice", "Tax Invoice", Label("invoice number", "Invoice no:")),
    ("credit note", "Credit note due to cancellation", Label("credit note number", "Credit note no.:")),
)
# In the order in which they are printed, below the number of the document. A line disappears when it is empty.
OTHER_NUMBERS = (
    ("order_number", Label("order number", "Order no:")),
    ("customer_number", Label("customer number", "Customer no:")),
    ("original_invoice_number", Label("original invoice number", "Original invoice no:")),
)
TOP_LABELS = (
    TITLE,
    *(label for _, _, label in KINDS),
    *(label for _, label in OTHER_NUMBERS),
)
# In units of the usual font size, from the top of one line to the top of the next.
TITLE_TO_NUMBER = 3.29
BUYER_TO_TITLE = 8.48
SENDER_TO_BUYER = 1.83
SELLER_LINE = LINE * SELLER
SENDER_LINE = LINE * SMALL
# A number that is longer than this goes on in the next line.
NUMBER_WIDTH = 54
SOME_LABEL = r"^[^:0-9]{1,40}:(?=\s|$)"
BULLET = "\N{BULLET}"


class Entry(NamedTuple):
    """A line that starts with a label, and the lines that continue it."""

    name: str
    label: Label
    text: Text
    lines: list[Text]


def read_parties(document: Document, frame: Frame, lines: Sequence[Text], title: Text) -> None:
    """Reads the seller at the right edge, its small copy above the buyer, and the buyer."""
    seller = [line for line in lines if frame.is_text(line, SELLER, SELLER_START)]
    sender = [line for line in lines if frame.is_text(line, SMALL)]
    has_sender = _is_block(frame, sender, SENDER_LINE)
    if has_sender and _is_block(frame, seller, SELLER_LINE):
        _read_seller(document, seller, sender)
    buyer = [line for line in lines if frame.is_text(line)]
    if _is_block(frame, buyer, LINE) and _is_buyer(frame, sender, buyer, title):
        document.data.read("buyer", *buyer)


def _is_buyer(frame: Frame, sender: Sequence[Text], buyer: Sequence[Text], title: Text) -> bool:
    """Tells whether the lines stand between the sender and the title without another text among them."""
    first, last = buyer[0], buyer[-1]
    if sender and not frame.follows(sender[-1], first, SENDER_TO_BUYER):
        return False
    return frame.follows(last, title, BUYER_TO_TITLE)


def read_title(document: Document, title: Text) -> Label | None:
    """Reads the title, and returns the label that the number of such a document has, if that is known."""
    # An unknown wording with digits is more than a title.
    claim = document.label if title.search("[0-9]") else document.label_by_place
    if not claim(title, TITLE):
        return None
    for kind, wording, label in KINDS:
        if title.text == wording:
            document.data.derive("kind", kind)
            return label
    return None


def read_numbers(document: Document, frame: Frame, lines: Sequence[Text], known: Label | None) -> None:
    """Reads the lines from the title to the table: labels with numbers, and the date at the end of the first."""
    title, first, *others = lines
    if not frame.follows(title, first, TITLE_TO_NUMBER):
        return
    number, *rest = first.cells
    if len(rest) == 1 and frame.reaches_end(rest[0]):
        document.data.read("issue_date", rest[0], convert=parse_date)
    label = number.search(SOME_LABEL)
    if label and frame.is_text(number):
        found = known or _find_known(label)
        invoice_number = number.within(left=label.right)
        entries = [Entry("invoice_number", found, label, [invoice_number])]
        _add_entries(frame, entries, number, others)
        _read_entries(document, entries)


def _add_entries(frame: Frame, entries: list[Entry], before: Text, lines: Sequence[Text]) -> None:
    """Finds the labels in the other lines, and adds the lines that continue a number, until one is not certain."""
    for line in lines:
        is_next = frame.follows(before, line, LINE)
        if not is_next or not frame.is_text(line):
            return
        entry = _find_entry(line)
        if entry:
            entries.append(entry)
        elif frame.is_wrapped(before, line, NUMBER_WIDTH):
            entries[-1].lines.append(line)
        else:
            return
        before = line


def _is_block(frame: Frame, lines: Sequence[Text], distance: float) -> bool:
    """Tells whether there are lines, which all follow each other."""
    are_near = [frame.follows(*pair, distance) for pair in pairwise(lines)]
    return bool(lines) and all(are_near)


def _read_seller(document: Document, seller: Sequence[Text], sender: Sequence[Text]) -> None:
    """Reads the name and the address, which the sender line repeats with bullets between them.

    So it is certain where the name ends, and that no other text has come into one of the two.
    """
    parts = _squash(sender).split(BULLET)
    if _squash(seller) != "".join(parts):
        return
    for count in range(1, len(seller) + 1):
        if _squash(seller[:count]) == parts[0]:
            document.data.read("seller_name", *seller[:count])
            document.data.read("seller_address", *seller[count:])
            document.variable_text("sender", *sender)
            return


def _squash(lines: Iterable[Text]) -> str:
    """Joins the lines without any space."""
    texts = [line.text for line in lines]
    return re.sub(r"\s", "", "".join(texts))


def _find_known(text: Text) -> Label:
    """Finds the label whose wording this is. An unknown one is taken for the number of an invoice."""
    labels = [label for _, _, label in KINDS]
    known = [label for label in labels if label.is_known(text.text)]
    return (known or labels)[0]


def _find_entry(line: Text) -> Entry | None:
    """Finds the label with which a line starts."""
    for name, label in OTHER_NUMBERS:
        found = line.find_words(label)
        if found and found.left == line.left:
            return Entry(name, label, found, [line.within(left=found.right)])
    return None


def _has_label(text: Text) -> bool:
    return any(text.find_words(label) for _, label in OTHER_NUMBERS)


def _read_entries(document: Document, entries: Sequence[Entry]) -> None:
    order = [name for name, _ in OTHER_NUMBERS]
    places = [order.index(entry.name) for entry in entries[1:]]
    # A text that wraps can start a line with the wording of a label. Then nobody can tell which one is the label.
    first_lines = [entry.lines[0] for entry in entries]
    has_label = any(map(_has_label, first_lines))
    if has_label or places != sorted(set(places)):
        return
    for name, label, text, lines in entries:
        if document.label_by_place(text, label):
            document.data.read(name, *lines)
