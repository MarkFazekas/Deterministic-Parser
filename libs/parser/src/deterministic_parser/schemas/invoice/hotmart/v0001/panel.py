"""Reads the panel at the top right: the title, the numbers of the document and its dates."""

from itertools import product
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.codes import is_code
from deterministic_parser.schemas.invoice.hotmart.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.hotmart.v0001.frame import (
    CONTENT_END,
    LINE,
    TITLE_TO_LABEL,
    USUAL,
    VALUE_START,
)
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import NUMBERS, TITLE, has_any_label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance, Frame, Heading

# From the last line of a value to the next label, which is smaller, and from a label without a value to the next one.
NEXT_ROW: Distance = (22, 25)
AFTER_EMPTY: Distance = (16.5, 23.2)
VALUE_WIDTH = CONTENT_END - VALUE_START - 4
CODES = ("invoice_number", "transaction_number")
DATES = ("purchase_date", "issue_date")


class Row(NamedTuple):
    """A label, and the lines of the value beside it."""

    label: Text
    lines: list[Text]


def read_panel(document: Document, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads the title, and the rows if their labels are certain."""
    document.label(heading.title, TITLE)
    rows = _find_rows(heading, lines)
    pairs = zip(_find_known(rows), rows, strict=False)
    for (name, label), row in pairs:
        if _is_clear(name, row.lines):
            document.label(row.label, label)
            _read_row(document, name, row)


def _find_rows(heading: Heading, lines: Sequence[Text]) -> list[Row]:
    """Finds the rows below the title, until one is not where the next row must be."""
    rows: list[Row] = []
    for line in lines:
        if not _add_line(heading, rows, line):
            break
    return rows


def _is_clear(name: str, lines: Sequence[Text]) -> bool:
    """Tells whether the lines have the form of this value and no second label."""
    if name in CODES:
        return not lines or is_code(lines)
    return not any(map(has_any_label, lines))


def _read_row(document: Document, name: str, row: Row) -> None:
    if name in DATES:
        document.data.read(name, *row.lines, convert=parse_date)
    else:
        document.data.read(name, *row.lines)


def _find_known(rows: Sequence[Row]) -> Sequence[tuple[str, Label]]:
    """Finds the known labels of the rows, or nothing if they are not in the order of the layout."""
    wordings = [row.label.text for row in rows]
    labels = [label for _, label in NUMBERS]
    pairs = product(wordings, labels)
    known = [label for wording, label in pairs if label.is_known(wording)]
    places = list(map(labels.index, known))
    is_ordered = places == sorted(set(places))
    has_unknown = len(places) != len(rows)
    # The number of the invoice is always there.
    has_first = places[:1] == [0]
    if has_unknown or not is_ordered or not has_first:
        return ()
    return [NUMBERS[place] for place in places]


def _add_line(heading: Heading, rows: list[Row], line: Text) -> bool:
    """Adds what a line has for the panel, beside which the seller stands; a label at another place is the end."""
    frame = heading.frame
    printed = [cell for cell in line.cells if frame.is_text(cell, USUAL, VALUE_START)]
    labels = list(filter(frame.is_label, line.cells))
    if labels:
        is_next = _is_next(heading, rows, labels[0])
        if is_next:
            rows.append(Row(labels[0], printed))
        return is_next
    if rows and _continues(frame, rows[-1], printed):
        rows[-1].lines.extend(printed)
    return True


def _is_next(heading: Heading, rows: Sequence[Row], label: Text) -> bool:
    frame, title = heading
    if not rows:
        return frame.is_below(title, label, TITLE_TO_LABEL)
    above, lines = rows[-1]
    if not lines:
        return frame.is_below(above, label, AFTER_EMPTY)
    # The rest of a long value moves the next label down, and any other text below it does not.
    return frame.is_below(lines[-1], label, NEXT_ROW)


def _continues(frame: Frame, row: Row, printed: Sequence[Text]) -> bool:
    """Tells whether a text continues the value above it, which had no space for the next word."""
    if not printed or not row.lines:
        return False
    pair = row.lines[-1], printed[0]
    is_next = frame.is_below(*pair, LINE)
    return is_next and frame.is_wrapped(*pair, VALUE_WIDTH)
