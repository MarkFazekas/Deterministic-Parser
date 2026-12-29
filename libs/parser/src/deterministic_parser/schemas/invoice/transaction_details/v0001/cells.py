"""Puts the cells of a table together, whose lines stand above and below the middle of their row."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import USUAL_SIZE
from deterministic_parser.schemas.invoice.transaction_details.v0001.labels import are_known

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import Frame, Lines

# All lengths are in points at the usual scale.
CELL_LINE = 8
SAME_PLACE = 1.3
# This space stays free at the right of a column. It is a little more than in any document.
COLUMN_SPACE = 4
# As parts of the font size. The space between two words is 0.25 to 0.28, and the one between two columns 0.33 or more.
# The engine cuts only at a gap of 0.4, so a narrower one is a cut only if a text stands exactly at the edge.
COLUMN_GAP = 0.3
CLEAR_GAP = 0.4
SAME_EDGE = 0.1

Cut = tuple["Text", "Text"]


class Table(NamedTuple):
    """The cells of the header, and the other lines of each page."""

    header: Lines
    pages: Sequence[Lines]


def find_table(document: Document, lines: Lines, columns: Sequence[Label]) -> Table | None:
    """Claims the header of a table, also where a page repeats it, and returns the cells of the first one."""
    if not lines or not are_known(lines[0].cells, columns):
        return None
    pages = []
    for number in sorted({line.page for line in lines}):
        first, *others = [line for line in lines if line.page == number]
        if are_known(first.cells, columns):
            for cell, label in zip(first.cells, columns, strict=True):
                document.label(cell, label)
            pages.append(others)
        else:
            pages.append([first, *others])
    return Table(lines[0].cells, pages)


def assemble(frame: Frame, rows: Lines, cells: Iterable[Text]) -> Iterator[Lines]:
    """Returns the lines of one column for each row, whose places are those of its amounts.

    As many lines stand below the middle of a row as above it. So a stray line is in no cell, and the lines of a cell
    that do not fit are left out.
    """
    waiting = [line for line in cells if line]
    for row in rows:
        distances = [frame.measure(row, line) for line in waiting]
        above = sum(distance < -SAME_PLACE for distance in distances)
        middle = sum(abs(distance) <= SAME_PLACE for distance in distances)
        count = 2 * above + middle
        first = -CELL_LINE * (count - 1) / 2
        places = [first + CELL_LINE * number for number in range(count)]
        cell, waiting = waiting[:count], waiting[count:]
        yield cell if _are_at(distances[:count], places) else []


def is_cell(frame: Frame, lines: Lines, left: float) -> bool:
    """Tells whether there are lines, and all are single texts that start at the edge of a column."""
    return bool(lines) and frame.are_texts(lines, USUAL_SIZE, left)


def is_amount(frame: Frame, text: Text, right: float) -> bool:
    """Tells whether this is a single text that ends at the edge of a column."""
    return frame.is_text(text, USUAL_SIZE) and frame.is_near(text.right, right)


def measure_column(frame: Frame, left: float, right: float) -> float:
    """Measures how much of a column a line can use."""
    return (right - left) / frame.unit - COLUMN_SPACE


def cut_before(line: Text, edge: float) -> Cut:
    """Cuts a line before the left edge of a column. If a text crosses the edge, both parts are empty."""
    if not line:
        return line, line
    tolerance = SAME_EDGE * line.size
    before = line.within(right=edge - tolerance)
    after = line.within(left=edge - tolerance)
    distance = abs(after.left - edge) if after else 0
    return _check_cut(before, after, _choose_gap(distance, tolerance))


def cut_after(line: Text, edge: float) -> Cut:
    """Cuts a line after the right edge of a column, in the same way."""
    if not line:
        return line, line
    tolerance = SAME_EDGE * line.size
    before = line.within(right=edge + tolerance)
    after = line.within(left=edge + tolerance)
    distance = abs(before.right - edge) if before else 0
    return _check_cut(before, after, _choose_gap(distance, tolerance))


def split_end(text: Text, pattern: str) -> Cut:
    """Splits what stands at the end, such as an amount, from the text beside it, which can nearly touch it."""
    last = text.search(rf"(?:^|(?<=\s)){pattern}$")
    if last is None:
        return text, _make_empty(text)
    return _check_cut(text.leave_out(last), last, COLUMN_GAP)


def _choose_gap(distance: float, tolerance: float) -> float:
    """Returns the smallest gap of a cut, by the distance of a text from the edge of its column."""
    return COLUMN_GAP if distance <= tolerance else CLEAR_GAP


def _check_cut(before: Text, after: Text, smallest: float) -> Cut:
    """Returns the parts if the gap between them is that of two columns, and nothing if a text is there."""
    if not before or not after:
        return before, after
    gap = after.left - before.right
    if gap < smallest * after.size:
        return _make_empty(before), _make_empty(after)
    return before, after


def _make_empty(text: Text) -> Text:
    return text.pick(())


def _are_at(distances: Sequence[float], places: Sequence[float]) -> bool:
    if len(distances) != len(places):
        return False
    pairs = zip(distances, places, strict=True)
    differences = [distance - place for distance, place in pairs]
    return all(abs(difference) <= SAME_PLACE for difference in differences)
