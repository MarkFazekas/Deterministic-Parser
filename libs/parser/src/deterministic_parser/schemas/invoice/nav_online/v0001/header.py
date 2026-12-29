"""Finds the header of the table, whose labels have up to four lines and stand around the same middle."""

from itertools import pairwise
from operator import attrgetter
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    CELL,
    CELL_RIGHT,
    find_height,
    follows,
    is_block,
    is_left,
    is_right,
    is_same,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import (
    GROSS_AMOUNT,
    ITEM_NAME,
    NET_AMOUNT,
    QUANTITY,
    UNIT,
    UNIT_PRICE,
    VAT_RATE,
    VAT_VALUE,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# A label with an odd number of lines and one with an even number stand half a line apart.
HALF_LINE = (5.8, 6.2)
COLUMN_LABELS = (ITEM_NAME, QUANTITY, UNIT, UNIT_PRICE, VAT_RATE, VAT_VALUE, NET_AMOUNT, GROSS_AMOUNT)


class Header(NamedTuple):
    """The lines of a header, and its labels from left to right."""

    lines: Sequence[Text]
    labels: Sequence[Text]

    def is_repeated_by(self, other: Header) -> bool:
        """Tells whether the labels of another header have the same left edges."""
        for label, repeated in zip(self.labels, other.labels, strict=True):
            if not is_same(label.left, repeated.left):
                return False
        return True


def find_header(body: Text) -> Header | None:
    """Finds the first lines that are only half a line apart, if they are the labels of all columns."""
    lines = _find_lines(body)
    labels = _find_labels(body.pick(lines))
    are_even = [_is_even(label, lines) for label in labels]
    if len(labels) != len(COLUMN_LABELS) or not all(are_even):
        return None
    first, last = labels[0], labels[-1]
    is_in_place = is_same(first.left, CELL) and is_same(last.right, CELL_RIGHT)
    return Header(lines, labels) if is_in_place else None


def _find_lines(body: Text) -> Sequence[Text]:
    """Finds the first lines that are half a line apart."""
    lines: list[Text] = []
    for before, line in pairwise(body.lines):
        if follows(before, line, HALF_LINE):
            lines += (line,) if lines else (before, line)
        elif lines:
            break
    return lines


def _find_labels(header: Text) -> Sequence[Text]:
    """Puts the cells together that stand below each other."""
    labels: list[Text] = []
    for cell in sorted(header.cells, key=attrgetter("left")):
        last = labels.pop() if labels else cell
        if cell.left < last.right:
            labels.append(header.pick((last, cell)))
        else:
            labels += (last, cell)
    return labels


def _is_even(label: Text, header: Sequence[Text]) -> bool:
    """Tells whether the lines of a label start or end at one edge and stand around the middle of the header."""
    lines = label.lines
    is_left_aligned = all(is_left(line, label.left) for line in lines)
    is_right_aligned = all(is_right(line, label.right) for line in lines)
    is_centered = is_same(find_height(lines), find_height(header))
    return is_block(lines) and is_centered and (is_left_aligned or is_right_aligned)
