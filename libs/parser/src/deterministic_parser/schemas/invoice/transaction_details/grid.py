"""Finds the fields at the top, which stand in rows of up to four columns and move up when one is missing."""

from functools import partial
from itertools import compress, count, pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details import labels

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.design import FieldForms, Form
    from deterministic_parser.schemas.invoice.transaction_details.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.transaction_details.parts import Parts

    # The texts of one line, by their columns.
    Cells = Sequence[Text]

# All lengths are in points at the usual scale.
# This space stays free at the right of a column. It is a little more than in any document.
COLUMN_SPACE = 13.5
SAME_ROW = 2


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
    forms = parts.frame.design.fields
    # The first line has the labels of the first row.
    are_starts = (_are_labels(forms, line) for line in lines[1:])
    starts = compress(count(1), are_starts)
    fields = []
    for start, end in pairwise([0, *starts, len(lines)]):
        row = lines[start:end]
        if _is_closed(parts, row, end):
            fields += _make_fields(parts.frame, row, edges)
    return fields


def find_label(forms: FieldForms, text: Text) -> Label | None:
    """Finds the label of a field. The one of the note goes on with the name of the seller."""
    known = (*forms.labels, labels.GROSS)
    note = text.find_words(labels.NOTE)
    if note and note.indexes[0] == text.indexes[0]:
        return labels.NOTE if labels.NOTE in known else None
    return next((label for label in known if label.is_known(text.text)), None)


def are_at_place(frame: Frame, field: Field, form: Form) -> bool:
    """Tells whether each line of a value stands where it must below the label."""
    label, lines = field.wording, field.lines
    if not lines or not frame.is_text(label, frame.design.text.size):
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


def _are_labels(forms: FieldForms, cells: Cells) -> bool:
    found = [find_label(forms, text) for text in cells if text]
    return bool(found) and all(found)


def _is_closed(parts: Parts, row: Sequence[Cells], end: int) -> bool:
    """Tells whether the next part stands where it must below the last line, so that no stray text is there."""
    frame, lines = parts.frame, parts.fields
    texts = [cell for cells in row for cell in cells if cell]
    last = _find_last(frame, texts)
    forms = frame.design.fields
    size = round(last.size / frame.unit)
    to_row, to_heading = forms.ends.get(size, forms.usual_ends)
    if end < len(lines):
        return frame.precedes(last, lines[end], to_row)
    return frame.precedes(last, parts.sections[0].heading, to_heading)


def _find_last(frame: Frame, texts: Lines) -> Text:
    """Finds the text that ends a row, which is the largest one of its last line.

    Fonts state the top of their letters differently, so the larger status need not be exactly beside the others.
    """
    lowest = max(text.top for text in texts)
    beside = [text for text in texts if frame.is_near(text.top, lowest, SAME_ROW)]
    return max(beside, key=lambda text: text.size)


def _make_fields(frame: Frame, row: Sequence[Cells], edges: Sequence[float]) -> list[Field]:
    # The space at the right of the last column can be outside the content.
    space = COLUMN_SPACE - frame.design.fields.space
    last_end = frame.right + space * frame.unit
    ends = [*edges[1:], last_end]
    columns = list(zip(*row, strict=True))
    make = partial(_make_field, frame)
    made = map(make, edges, ends, columns, strict=True)
    return list(filter(None, made))


def _make_field(frame: Frame, left: float, right: float, column: Cells) -> Field | None:
    wording, *lines = column
    label = find_label(frame.design.fields, wording) if wording else None
    if label is None:
        return None
    width = (right - left) / frame.unit - COLUMN_SPACE
    return Field(label, wording, list(filter(None, lines)), width)
