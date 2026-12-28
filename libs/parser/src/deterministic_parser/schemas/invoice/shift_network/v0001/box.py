"""Reads the box below the title, which has the two dates and the number of the invoice."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.shift_network.v0001.dates import (
    is_like_date,
    parse_full_date,
    parse_named_date,
)
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import LINE, SAME_EDGE, USUAL
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import (
    DUE_DATE,
    INVOICE_NUMBER,
    ISSUE_DATE,
    Labels,
    is_plain_number,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame, Heading

    Lines = Sequence[Text]

COLUMN_COUNT = 3
NUMBER = re.compile(r"\S*[0-9]\S*")
# In units of the usual font size, from the top of the labels to the top of the first line.
LABELS_TO_BOX = 1.75
# The box is higher than one line, which stands in the middle of it.
SINGLE_LINE_SPACE = 0.417
# From the top of the title. The seller stands below it.
BOX_END = 12.8
# A number that is shorter than this always fits in one line.
NUMBER_WIDTH = 21


class _Box:
    """The texts in the box, which are centred below their labels."""

    def __init__(self, heading: Heading, lines: Sequence[Text]) -> None:
        """Takes the lines of the box."""
        self.frame = heading.frame
        self.labels = heading.labels
        cells = [cell for line in lines for cell in line.cells]
        self.texts = [cell for cell in cells if self.frame.has_size(cell, USUAL)]

    def find_column(self, label: Text) -> list[Text]:
        """Finds the texts with the same middle as a label."""
        middle = label.left + label.right
        tolerance = 2 * SAME_EDGE * self.frame.unit
        found = []
        for text in self.texts:
            distance = text.left + text.right - middle
            if abs(distance) <= tolerance:
                found.append(text)
        return found

    def is_centred(self, column: Sequence[Text], line_count: int) -> bool:
        """Tells whether the lines stand in the middle of the box, whose height depends on the longest column."""
        free_lines = line_count - len(column)
        top = LABELS_TO_BOX + free_lines * LINE / 2
        if line_count == 1:
            top += SINGLE_LINE_SPACE
        for place, text in enumerate(column):
            distance = top + place * LINE
            if not self.frame.follows(self.labels, text, distance):
                return False
        return True


def split_box(heading: Heading, lines: Lines) -> tuple[Lines, Lines]:
    """Splits the lines above the table into those of the box and the others."""
    end = heading.title.top + BOX_END * heading.frame.unit
    count = len([line for line in lines if line.top < end])
    return lines[:count], lines[count:]


def read_box(document: Document, labels: Labels, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads the three columns, which may be empty."""
    if len(heading.labels.cells) != COLUMN_COUNT:
        return
    box = _Box(heading, lines)
    issue_date, number, due_date = heading.labels.cells
    numbers = box.find_column(number)
    line_count = max(len(numbers), 1)
    is_one = _is_one_number(heading.frame, numbers)
    is_number = is_one and box.is_centred(numbers, line_count)
    if labels.claim(number, INVOICE_NUMBER) and is_number:
        document.data.read("invoice_number", *numbers)
    days = box.find_column(issue_date)
    if labels.claim(issue_date, ISSUE_DATE) and box.is_centred(days, line_count):
        document.data.read("issue_date", *days, convert=parse_named_date)
    due_days = box.find_column(due_date)
    if labels.claim(due_date, DUE_DATE) and box.is_centred(due_days, line_count):
        document.data.read("due_date", *due_days, convert=parse_full_date)


def _is_one_number(frame: Frame, lines: Sequence[Text]) -> bool:
    """Tells whether each line but the first one is the rest of a long number, and none has a label."""
    joined = "".join(line.text for line in lines)
    if not all(map(is_plain_number, lines)) or not _has_form(joined):
        return False
    pairs = pairwise(lines)
    return all(frame.is_wrapped(*pair, NUMBER_WIDTH) for pair in pairs)


def _has_form(number: str) -> bool:
    """Tells whether a text has the form of a number: a digit, no space, and not that of a date."""
    return NUMBER.fullmatch(number) is not None and not is_like_date(number)
