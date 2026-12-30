"""Finds the parts of a page by their places: the title, the number, the two boxes, the terms and the last line."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.innvoice.v0001.frame import (
    FOOT,
    LARGE,
    LEFT,
    ends_at,
    follows,
    is_at_height,
    is_text,
    split_by_left,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

FOOT_TOP = 816.1
# Notes, items and the summary end above this.
ABOVE_FOOT = 812
FOOT_LEFT = 50.2
NUMBER_RIGHT = 482
PAGE_LEFT = 500.5

TITLE_MIDDLE = 308.8
TITLE_TOPS = (59, 78.4)
# The number of an invoice starts with a space, so it stands a little beside the middle of its label.
NUMBER_MIDDLE = 476.8
NUMBER_LABEL_TOP = 74.8
NUMBER_TOP = 87.5
SAME_MIDDLE = 1.7

# Below the title and the number.
BOXES_TOP = 115
# Between the two boxes.
BOX_GAP = 300
TERM_LEFTS = (LEFT, 180.3, 305.1, 430)
TO_TERMS = 23.2
NEXT_LINE = 8.8


class Foot(NamedTuple):
    """The last line of a page."""

    page_number: Text
    # The same as at the top.
    number: Text | None
    # What the program says about itself.
    program: Text | None


class Top(NamedTuple):
    """What stands above the table on the first page."""

    title: Sequence[Text]
    number_label: Text | None
    number: Text | None
    seller: Sequence[Text]
    buyer: Sequence[Text]
    # One for each place. That of the date of supply is empty in a proforma.
    term_labels: Sequence[Text]
    # None at all if the line is missing. The first one is missing if it goes on on the next line, which can be a stray
    # text too.
    terms: Sequence[Text | None]
    # The table and all below it.
    rest: Text


def find_foot(page: Text) -> Foot | None:
    """Finds the last line of a page by its page number."""
    lines = [line for line in page.lines if is_at_height(line, FOOT_TOP)]
    cells = [cell for line in lines for cell in line.cells]
    at_right = [cell for cell in cells if starts_at(cell, PAGE_LEFT, FOOT)]
    numbers = [cell for cell in at_right if cell.search("^[0-9]+/[0-9]+$")]
    if len(numbers) != 1:
        return None
    return Foot(
        page_number=numbers[0],
        number=next((cell for cell in cells if ends_at(cell, NUMBER_RIGHT, FOOT)), None),
        program=next((cell for cell in cells if starts_at(cell, FOOT_LEFT, FOOT)), None),
    )


def find_title(page: Text) -> Sequence[Text]:
    """Finds the lines of the title. A second line without the first one is no title."""
    lines = [_find_centered(page, TITLE_MIDDLE, top, LARGE) for top in TITLE_TOPS]
    return [line for line in lines if line] if lines[0] else ()


def find_top(page: Text) -> Top:
    """Finds the parts above the table, in which the terms have a line that no other part looks like."""
    above, labels, below = _split_at_terms(page.within(top=BOXES_TOP).lines)
    terms, rest = _find_values(labels, below)
    boxes = page.pick(above)
    return Top(
        title=find_title(page),
        number_label=_find_centered(page, NUMBER_MIDDLE, NUMBER_LABEL_TOP),
        number=_find_centered(page, NUMBER_MIDDLE, NUMBER_TOP, LARGE),
        seller=boxes.take_column_lines(right=BOX_GAP),
        buyer=boxes.take_column_lines(left=BOX_GAP),
        term_labels=_split_terms(labels),
        terms=terms,
        rest=page.pick(rest),
    )


def _split_at_terms(lines: Lines) -> tuple[Lines, Text, Lines]:
    """Finds the line with the labels of the terms, and returns the lines above it, that line and those below it."""
    for place, line in enumerate(lines):
        if _split_terms(line):
            return lines[:place], line, lines[place + 1 :]
    message = "The line with the payment method and the dates is missing"
    raise SchemaError(message)


def _find_values(labels: Text, below: Lines) -> tuple[Sequence[Text | None], Lines]:
    """Finds the values below the labels, and returns the lines below them."""
    if not below or not follows(labels, below[0], TO_TERMS):
        return (), below
    line, *rest = below
    printed = split_by_left(line, TERM_LEFTS)
    if not printed:
        return (), below
    following = [other for other in rest[:1] if starts_at(other, LEFT)]
    if any(follows(line, other, NEXT_LINE) for other in following):
        return [None, *printed[1:]], rest
    return printed, rest


def _split_terms(line: Text) -> Sequence[Text]:
    """Splits the line with the labels. Only that of the date of supply can be missing."""
    labels = split_by_left(line, TERM_LEFTS)
    if not labels:
        return ()
    method, issued, _, due = labels
    return labels if method and issued and due else ()


def _find_centered(page: Text, middle: float, top: float, size: float = 8) -> Text | None:
    """Finds a text of a size around a place."""
    for cell in page.within(bottom=BOXES_TOP).cells:
        distance = (cell.left + cell.right) / 2 - middle
        is_in_middle = abs(distance) <= SAME_MIDDLE
        if is_in_middle and is_at_height(cell, top) and is_text(cell, size):
            return cell
    return None
