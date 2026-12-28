"""Finds the five columns below the title: labels, and the lines below them."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import SMALL_SIZE
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import DETAILS, PAYMENT
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines

# The columns have the same width, but the last one can start a little later, at this part of the width.
LATE_COLUMN = 0.8305
# All lengths are in points at the usual scale. The payment method may be moved a little, down and to the right.
SMALL_MOVE = 1.5
# From the labels to the first line and from line to line, where the lines are close, and where they are not.
CLOSE_START = 13.5
CLOSE_LINE = 12
WIDE_LINE = 18
# The first line of a page, and the space below the last one.
PAGE_TOP = 47.98
LOWER_MARGIN = 53.4


class Form(NamedTuple):
    """The distances in the columns. Each receipt has one of two forms."""

    # From the labels to the first line.
    start: float
    # From line to line.
    line: float

    @property
    def extra(self) -> float:
        """The space that wider lines add above and below them."""
        return (self.line - CLOSE_LINE) / 2


FORMS = (Form(CLOSE_START, CLOSE_LINE), Form(WIDE_LINE, WIDE_LINE))


class Column(NamedTuple):
    """A label and the lines below it."""

    label: Text
    lines: Lines


def split_columns(frame: Frame, lines: Lines) -> list[Column]:
    """Cuts the lines into the columns. A text that crosses an edge is in none of them."""
    count = len(DETAILS)
    parts = [index / count for index in range(1, count)]
    edges = list(map(frame.place, parts))
    last = lines[0].find_words(PAYMENT)
    if last and frame.is_near(last.left, frame.place(LATE_COLUMN)):
        edges[-1] = last.left
    rows = [_cut(line, edges) for line in lines]
    columns = []
    for label, *below in zip(*rows, strict=True):
        texts = [text for text in below if text]
        columns.append(Column(label, texts))
    return columns


def find_form(frame: Frame, columns: list[Column]) -> Form | None:
    """Finds the distances, which are the same in all columns."""
    filled = [column for column in columns if column.label and column.lines]
    for form in FORMS:
        if filled and all(_starts_below(frame, column, form) for column in filled):
            return form
    return None


def is_clear(frame: Frame, column: Column, form: Form) -> bool:
    """Tells whether a column has a label and lines that follow each other without a gap."""
    label, lines = column
    if not lines or not _starts_below(frame, column, form):
        return False
    texts = (label, *lines)
    are_texts = all(frame.is_text(text, SMALL_SIZE) for text in texts)
    follow = [_goes_on(frame, *pair, form) for pair in pairwise(lines)]
    return are_texts and all(follow)


def _cut(line: Text, edges: list[float]) -> list[Text]:
    parts = []
    rest = line
    for edge in edges:
        before, rest = rest.cut_before(edge)
        parts.append(before)
    return [*parts, rest]


def _starts_below(frame: Frame, column: Column, form: Form) -> bool:
    """Tells whether the first line is at its place. The payment method stands a little lower."""
    label, lines = column
    distances = (form.start, form.start + SMALL_MOVE)
    if not label:
        return False
    return frame.follows(label, lines[0], *distances)


def _goes_on(frame: Frame, before: Text, after: Text, form: Form) -> bool:
    """Tells whether a line follows another one, at the top of the next page only if this one is full."""
    if before.page == after.page:
        return frame.follows(before, after, form.line)
    top = (PAGE_TOP + form.extra) * frame.unit
    bottom = LOWER_MARGIN * frame.unit
    flow = TextFlow.between((before, after), (top, bottom))
    is_first = frame.is_near(after.top, top)
    return is_first and flow.goes_on(before, after, form.line * frame.unit)
