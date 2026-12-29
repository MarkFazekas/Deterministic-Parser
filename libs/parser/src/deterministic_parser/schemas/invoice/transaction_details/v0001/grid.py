"""Finds the fields at the top, which stand in rows of up to four columns and move up when one is missing."""

from itertools import compress, count, pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001 import labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import (
    HEADING_SIZE,
    SMALL_LINE,
    SMALL_SIZE,
    USUAL_SIZE,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Frame, Lines, Range
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Parts

    # The texts of one line, by their columns.
    Cells = Sequence[Text]

# All lengths are in points at the usual scale.
# This space stays free at the right of a column. It is a little more than in any document.
COLUMN_SPACE = 13.5
SAME_ROW = 2
STATUS_INDENT = 1.5
STATUS_LINE = 16.5
# From the last line of a row to the next row, and to the first heading, by the size of that line.
SMALL_ENDS = ((27, 31), (14, 18))
STATUS_ENDS = ((27, 35), (20, 25))
GROSS_ENDS = ((27, 35), (14, 26))
ENDS: Mapping[int, tuple[Range, Range]] = MappingProxyType(
    {SMALL_SIZE: SMALL_ENDS, USUAL_SIZE: STATUS_ENDS, HEADING_SIZE: GROSS_ENDS},
)


class Form(NamedTuple):
    """How the value of a field is printed below its label."""

    size: float = SMALL_SIZE
    indent: float = 0
    first: Range = (9.4, 12.8)
    line: float = SMALL_LINE


USUAL_FORM = Form()
STATUS_FORM = Form(USUAL_SIZE, STATUS_INDENT, (9.4, 14), STATUS_LINE)
GROSS_FORM = Form(HEADING_SIZE, first=(9.4, 17))


class Field(NamedTuple):
    """A label with the lines below it."""

    label: Label
    wording: Text
    lines: Lines
    # How much of the column a line can use.
    width: float

    @property
    def text(self) -> str:
        """The value without its line breaks."""
        return "".join(line.text for line in self.lines)


def find_fields(parts: Parts) -> list[Field]:
    """Finds the fields row by row. A row with a text that is not at its place is left out."""
    edges = [cell.left for cell in parts.fields[0].cells]
    lines = [_split_line(line, edges) for line in parts.fields]
    # The first line has the labels of the first row.
    are_starts = map(_are_labels, lines[1:])
    starts = compress(count(1), are_starts)
    fields = []
    for start, end in pairwise([0, *starts, len(lines)]):
        row = lines[start:end]
        if _is_closed(parts, row, end):
            fields += _make_fields(parts.frame, row, edges)
    return fields


def find_label(text: Text) -> Label | None:
    """Finds the label of a field. The one of the note goes on with the name of the seller."""
    note = text.find_words(labels.NOTE)
    if note and note.indexes[0] == text.indexes[0]:
        return labels.NOTE
    printed = text.text
    for label in (*labels.FIELDS, labels.GROSS):
        if label.is_known(printed):
            return label
    return None


def are_at_place(frame: Frame, field: Field, form: Form = USUAL_FORM) -> bool:
    """Tells whether each line of a value stands where it must below the label."""
    label, lines = field.wording, field.lines
    if not lines or not frame.is_text(label, SMALL_SIZE):
        return False
    edge = label.left + form.indent * frame.unit
    if not frame.are_texts(lines, form.size, edge):
        return False
    is_near = frame.follows(label, lines[0], form.first)
    return is_near and frame.are_connected(lines, form.line)


def _split_line(line: Text, edges: Sequence[float]) -> Cells:
    """Splits a line at the left edges of the columns."""
    cells = []
    rest = line
    for edge in reversed(edges[1:]):
        rest, cell = rest.cut_before(edge)
        cells.append(cell)
    return [rest, *reversed(cells)]


def _are_labels(cells: Cells) -> bool:
    printed = list(filter(None, cells))
    return bool(printed) and all(map(find_label, printed))


def _is_closed(parts: Parts, row: Sequence[Cells], end: int) -> bool:
    """Tells whether the next part stands where it must below the last line, so that no stray text is there."""
    frame, lines = parts.frame, parts.fields
    texts = [cell for cells in row for cell in cells if cell]
    lowest = max(text.top for text in texts)
    # Fonts state the top of their letters differently, so the larger status need not be exactly beside the others.
    beside = [text for text in texts if frame.is_near(text.top, lowest, SAME_ROW)]
    last = max(beside, key=lambda text: text.size)
    size = round(last.size / frame.unit)
    to_row, to_heading = ENDS.get(size, SMALL_ENDS)
    if end < len(lines):
        return frame.precedes(last, lines[end], to_row)
    return frame.precedes(last, parts.sections[0].heading, to_heading)


def _make_fields(frame: Frame, row: Sequence[Cells], edges: Sequence[float]) -> list[Field]:
    fields = []
    space = COLUMN_SPACE * frame.unit
    ends = [*edges[1:], frame.right + space]
    for column, cells in enumerate(zip(*row, strict=True)):
        wording, *lines = cells
        label = find_label(wording) if wording else None
        if label:
            width = ends[column] - edges[column] - space
            printed = list(filter(None, lines))
            fields.append(Field(label, wording, printed, width / frame.unit))
    return fields
