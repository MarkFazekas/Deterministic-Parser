"""Reads the terms, which stand beside the totals, and the bank details below them. Both may be missing."""

from itertools import compress, pairwise
from math import inf, isclose
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.wise_web.v0001.lines import take_lines
from deterministic_parser.schemas.spacing import drop_crowded, measure_distance

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_web.v0001.table import Table
    from deterministic_parser.schemas.invoice.wise_web.v0001.totals import Closing, Total

TERMS = Label("terms", "TERMS")
BANK_DETAILS = Label("bank details", "BANK ACCOUNT DETAILS")
# In units of the font size, from the top of one line to the top of the next. Lines of a text are about 1.15 apart.
# After a label the distance is larger, also if the text below it starts with an empty line.
HEADING_DISTANCES = (1.7, 2.85)
HEADING_TOLERANCE = 0.2
# Twice the distance of the lines, which is around an empty line, is shorter than the distance above a label.
LONGEST_DISTANCE = 2.6
LINE_DISTANCE = 1.15
COUNT_TOLERANCE = 0.13
# From the line above the bank details to their label, which stays with the first lines below it.
BLOCK_DISTANCE = 4.5
KEPT_LINES = 3
# After more than four empty lines, a line may also be the footer of a browser.
MOST_LINES = 5


class Below(NamedTuple):
    """The lines below the total, and the places of those that have the distances of a label."""

    lines: Sequence[Text]
    headings: Sequence[int]

    @property
    def terms(self) -> Sequence[Text]:
        """The lines above the first heading, which can only continue the terms."""
        return self.lines[: min(self.headings, default=None)]

    def list_details(self, start: int) -> Sequence[Text]:
        """Returns the lines below a heading, until the next one."""
        later = [heading for heading in self.headings if heading > start]
        return self.lines[start + 1 : min(later, default=None)]


def read_closing(document: Document, closing: Closing, total: Total, *, is_foreign: bool) -> None:
    """Reads the lines from the first row of the totals on.

    The terms may go on below the total, also on the next page, until the label of the bank details. That label may
    only be unknown in a document in another language.
    """
    lines = closing.lines
    below_total = total.line_count + 1
    beside = lines[:below_total]
    below = _find_below(closing, beside[-1], lines[below_total:])
    start = _find_bank_details(closing.table, beside[-1], below, is_foreign=is_foreign)
    is_first = start in below.headings[:1]
    _read_terms(document, closing, beside, below, is_complete=is_first)
    if start is None:
        return
    if document.label_by_place(below.lines[start], BANK_DETAILS):
        details = _take_details(closing, below.list_details(start))
        document.data.read("bank_details", *details)


def _take_details(closing: Closing, lines: Sequence[Text]) -> list[Text]:
    table = closing.table
    parts = [_drop_right_cells(line, closing) for line in _take_text(lines)]
    details = [line for part in parts for line in take_lines(part, table.header.left)]
    return drop_crowded(table.take_connected(details))


def _find_below(closing: Closing, total_line: Text, lines: Sequence[Text]) -> Below:
    """Finds the headings, and leaves out everything from the first line that may be a heading but is not certain.

    That is a line with the distance of a label to what is below it, but too near to what is above it. The lines of
    the terms never have this distance, so it is a label that the terms have nearly reached.
    """
    lines = [line for line in lines if line.left < closing.edge]
    pairs = pairwise((total_line, *lines))
    is_apart = [measure_distance(*pair) > LONGEST_DISTANCE for pair in pairs]
    places = _find_labels(closing.table, lines)
    # The last line of the terms can have the same distance to the label.
    last_lines = {place - 1 for place in places}
    doubtful = {place for place in places if not is_apart[place]}
    limit = min(doubtful - last_lines, default=len(lines))
    places = [place for place in places if place < limit]
    headings = [place for place in places if is_apart[place]]
    return Below(lines[:limit], headings)


def _find_labels(table: Table, lines: Sequence[Text]) -> list[int]:
    """Finds the lines that have the distance of a label to the line below them."""
    places = []
    for place, pair in enumerate(pairwise(lines)):
        is_aligned = table.is_at_the_start(lines[place])
        if is_aligned and _is_label_distance(measure_distance(*pair)):
            places.append(place)
    return places


def _find_bank_details(table: Table, above: Text, below: Below, *, is_foreign: bool) -> int | None:
    """Finds the only heading with the known wording, or the only one at all in a document with unknown labels.

    An unknown one at the top of a page can also be a stray text, unless the page before was full.
    """
    lines = [below.lines[index] for index in below.headings]
    is_known = [BANK_DETAILS.is_known(line.text) for line in lines]
    possible = list(compress(below.headings, is_known))
    if is_foreign and not possible:
        # With another text beside it, nobody can tell which of them is the label.
        is_single = [line.is_single for line in lines]
        possible = list(compress(below.headings, is_single))
        printed = (above, *below.lines)
        possible = [place for place in possible if _can_start(table, printed, place)]
    return possible[0] if len(possible) == 1 else None


def _can_start(table: Table, lines: Sequence[Text], place: int) -> bool:
    """Tells whether the bank details can start at a place, which counts from the second of the lines."""
    end = place + KEPT_LINES
    above, *block = lines[place : end + 1]
    return table.can_start(above, block, BLOCK_DISTANCE)


def _read_terms(
    document: Document, closing: Closing, beside: Sequence[Text], below: Below, *, is_complete: bool
) -> None:
    labels = closing.take_left_lines(beside[:1])
    if not labels or not document.label_by_place(labels[0], TERMS):
        return
    terms = closing.take_left_lines(beside[1:])
    rest = closing.take_left_lines(below.terms)
    # Where the label of the bank details does not follow, only what is near belongs to the terms for certain.
    above = (labels + terms)[-1]
    terms += rest if is_complete else _take_near_lines(rest, above)
    _, *connected = closing.table.take_connected(labels + terms)
    document.data.read("terms", *drop_crowded(connected))


def _is_label_distance(distance: float) -> bool:
    return any(isclose(distance, usual, abs_tol=HEADING_TOLERANCE) for usual in HEADING_DISTANCES)


def _take_near_lines(lines: Sequence[Text], above: Text) -> list[Text]:
    """Takes the lines until the first large gap. The first line on a new page is not left out here."""
    near: list[Text] = []
    for line in lines:
        distance = measure_distance(above, line)
        if LONGEST_DISTANCE < distance < inf:
            break
        near.append(line)
        above = line
    return near


def _take_text(lines: Sequence[Text]) -> list[Text]:
    """Takes the lines of one text, until a gap that is no whole number of empty lines, or too many of them."""
    text = list(lines[:1])
    for pair in pairwise(lines):
        if _is_gap(measure_distance(*pair)):
            break
        text.append(pair[1])
    return text


def _is_gap(distance: float) -> bool:
    if distance == inf or distance <= LONGEST_DISTANCE:
        return False
    line_count = distance / LINE_DISTANCE
    whole_count = round(line_count)
    if whole_count > MOST_LINES:
        return True
    return not isclose(line_count, whole_count, abs_tol=COUNT_TOLERANCE)


def _drop_right_cells(line: Text, closing: Closing) -> Text:
    """Leaves out what starts below the totals, where nothing of the bank details starts."""
    end = closing.edge
    return line.pick(cell for cell in line.cells if cell.left < end)
