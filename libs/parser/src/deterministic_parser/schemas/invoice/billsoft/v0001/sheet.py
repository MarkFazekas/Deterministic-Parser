"""Finds the parts that every page has: the title, two boxes, a row of terms, the header of the table and the foot."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001.frame import (
    BOX_LABEL,
    BUYER_LEFT,
    COPY_RIGHT,
    FOOT_LEFT,
    FOOT_RIGHT,
    PAGE_MIDDLE,
    SELLER_LEFT,
    TITLE,
    are_below,
    ends_at,
    follows,
    is_centered,
    is_text,
    split_cells,
    starts_at,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import BUYER, COLUMNS, SELLER, TERMS

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

# From the top of the page.
TITLE_TOP = (28, 30)
COPY_NOTE_TOP = (46, 47.2)
BOX_LABEL_TOP = (84.8, 86.2)
# From the top of the last line to the end of the page.
FOOT = (33, 35)
BETWEEN_FOOT_LINES = 15.2
PAGE_NUMBER = "(?P<number>[1-9][0-9]*) / (?P<count>[1-9][0-9]*)"
# The number of the copy stands before the number of the copies.
COPY = r"\D*(?P<number>[1-9][0-9]*)\D+(?P<count>[1-9][0-9]*)\D*"
TO_VALUES = 9.4
# From the top of one line to the top of the next.
# From the values to the header of the table, or from their labels if all of them are empty.
TO_HEADER = 30.2
WITHOUT_VALUES = 39.6


class Place(NamedTuple):
    """The copy to which a page belongs, and its number in that copy, as they are printed."""

    copy: int
    copy_count: int
    page: int
    page_count: int


class Foot(NamedTuple):
    """The two lines at the end of a page."""

    page_number: Text
    copy: Text
    # The number of the document.
    number: Text | None
    program: Text | None
    program_note: Text | None


class Sheet(NamedTuple):
    """The parts of a page. What is not at its place is in none of them, or it is a part of the body."""

    page: Text
    title: Text | None
    copy_note: Text | None
    seller: Text
    buyer: Text
    # The lines of the two boxes below their labels.
    boxes: Text
    terms: Sequence[Text]
    # The line below the labels of the terms, if one of them has a value.
    terms_line: Text | None
    header: Sequence[Text]
    body: Text
    foot: Foot
    place: Place

    def list_repeated(self) -> Iterator[Text]:
        """Lists every text that is the same on all pages of a copy, but not the line below the title."""
        above = self.page.within(bottom=self.header[0].bottom).cells
        yield from (cell for cell in above if cell != self.copy_note)
        foot = self.foot
        yield foot.copy
        yield from filter(None, (foot.number, foot.program, foot.program_note))

    def list_compared(self) -> Iterator[Text]:
        """Lists every text that is the same in all copies."""
        ignored = (self.foot.copy, self.foot.page_number, self.copy_note)
        yield from (cell for cell in self.page.cells if cell not in ignored)


class _Table(NamedTuple):
    """The rows between the boxes and the items."""

    terms: Sequence[Text]
    terms_line: Text | None
    header: Sequence[Text]


def find_sheet(page: Text) -> Sheet | None:
    """Finds the parts of a page, or nothing if one is missing that the layout always prints."""
    foot = find_foot(page)
    box_labels = find_box_labels(page)
    place = _find_place(foot) if foot else None
    if foot is None or box_labels is None or place is None:
        return None
    seller, buyer = box_labels
    rows = page.within(top=seller.bottom, bottom=foot.copy.top)
    table = _find_table(rows.lines)
    if table is None:
        return None
    above = page.within(bottom=seller.top)
    return Sheet(
        page=page,
        title=_find_in_middle(above, TITLE_TOP, TITLE),
        copy_note=_find_in_middle(above, COPY_NOTE_TOP),
        seller=seller,
        buyer=buyer,
        boxes=rows.within(bottom=table.terms[0].top),
        terms=table.terms,
        terms_line=table.terms_line,
        header=table.header,
        body=rows.within(top=table.header[0].bottom),
        foot=foot,
        place=place,
    )


def find_box_labels(page: Text) -> Sequence[Text] | None:
    """Finds the small labels of the two boxes, side by side."""
    highest, lowest = BOX_LABEL_TOP
    lines = page.within(bottom=lowest + 2 * BOX_LABEL).lines
    found = [line.cells for line in lines if highest <= line.top <= lowest]
    labels = found[0] if len(found) == 1 else ()
    if len(labels) != len((SELLER, BUYER)):
        return None
    seller, buyer = labels
    if not starts_at(seller, SELLER_LEFT, BOX_LABEL):
        return None
    return labels if starts_at(buyer, BUYER_LEFT, BOX_LABEL) else None


def find_foot(page: Text) -> Foot | None:
    """Finds the two lines around the page number, which stands in the middle at the end of the page."""
    page_number = _find_page_number(page)
    if page_number is None:
        return None
    above = [cell for cell in page.cells if follows(cell, page_number, BETWEEN_FOOT_LINES)]
    beside = [cell for cell in page.cells if follows(page_number, cell, 0)]
    copy = _find_right(above, COPY_RIGHT)
    if copy is None:
        return None
    return Foot(
        page_number=page_number,
        copy=copy,
        number=_find_left(above),
        program=_find_left(beside),
        program_note=_find_right(beside, FOOT_RIGHT),
    )


def _find_page_number(page: Text) -> Text | None:
    nearest, farthest = FOOT
    height = page.page_height
    last = page.within(top=height - farthest).cells
    centered = [cell for cell in last if is_centered(cell, PAGE_MIDDLE)]
    numbers = [cell for cell in centered if re.fullmatch(PAGE_NUMBER, cell.text)]
    if len(numbers) != 1:
        return None
    is_near = height - numbers[0].top < nearest
    return None if is_near else numbers[0]


def _find_place(foot: Foot) -> Place | None:
    copy = re.fullmatch(COPY, foot.copy.text)
    page = re.fullmatch(PAGE_NUMBER, foot.page_number.text)
    if copy is None or page is None:
        return None
    counted = (*copy.groups(), *page.groups())
    place = Place(*map(int, counted))
    if place.copy > place.copy_count or place.page > place.page_count:
        return None
    return place


def _find_table(lines: Sequence[Text]) -> _Table | None:
    """Finds the row of terms, which is the first line with five cells, and the header of the table below it."""
    for place, line in enumerate(lines):
        terms = split_cells(line)
        if len(terms) == len(TERMS):
            return _find_header(terms, lines[place + 1 :])
    return None


def _find_header(terms: Sequence[Text], lines: Sequence[Text]) -> _Table | None:
    """Finds the line below the labels of the terms, and the header."""
    above, distance = terms[0], WITHOUT_VALUES
    below = None
    if lines and follows(above, lines[0], TO_VALUES):
        below, distance = lines[0], TO_HEADER
        above = below
    for line in lines:
        cells = split_cells(line) if follows(above, line, distance) else ()
        # All labels of the table are at the height of the header.
        if len(cells) == len(COLUMNS) and are_below(cells, cells):
            return _Table(terms, below, cells)
    return None


def _find_in_middle(above: Text, tops: tuple[float, float], *size: float) -> Text | None:
    highest, lowest = tops
    lines = [line for line in above.lines if highest <= line.top <= lowest]
    centered = [line for line in lines if is_centered(line, PAGE_MIDDLE)]
    line = centered[0] if centered else None
    return line if line and is_text(line, *size) else None


def _find_left(cells: Sequence[Text]) -> Text | None:
    found = [cell for cell in cells if starts_at(cell, FOOT_LEFT)]
    return found[0] if found else None


def _find_right(cells: Sequence[Text], edge: float) -> Text | None:
    found = [cell for cell in cells if ends_at(cell, edge)]
    return found[0] if found else None
