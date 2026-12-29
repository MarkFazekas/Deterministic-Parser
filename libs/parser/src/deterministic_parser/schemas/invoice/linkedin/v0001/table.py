"""Puts the rows of the table together, which can go on over several pages."""

from dataclasses import dataclass, field
from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.linkedin.v0001.columns import find_headers, split_description, split_numbers
from deterministic_parser.schemas.invoice.linkedin.v0001.frame import (
    PARAGRAPH,
    SAME_HEIGHT,
    is_below,
    is_near,
    is_text,
    split_paragraphs,
)
from deterministic_parser.schemas.invoice.linkedin.v0001.wrapping import is_wrapped
from deterministic_parser.schemas.text_flow import Body, TextFlow

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.linkedin.v0001.columns import Headers, Numbers
    from deterministic_parser.schemas.invoice.linkedin.v0001.sheets import Sheet

    Lines = Sequence[Text]
    Distances = tuple[float, float]

# From the top of the last line to the top of the next one, as the least and the most. A row of one line is higher
# than its text, and the first headers have more space below them than the repeated ones.
ROW_TO_ROW = (28.5, 36.5)
HEADER_TO_ROW = (29.5, 35.5)
HEADER_TO_REST = 23.5
ROW_TO_TOTALS = (39, 47)
HEADER_TO_TOTALS = (40, 41.5)
# The numbers stand in the middle of a row, which has space below a name without details.
MIDDLE = 0.75
MIDDLE_OF_NAME = 3.9
# The table ends this far above the footer.
FOOTER_SPACE = 15.75


@dataclass(slots=True)
class Row:
    """An item or the discount."""

    # The name, and then the details.
    paragraphs: list[Lines]
    numbers: Numbers
    # Whether it goes on at the next page.
    is_broken: bool = False

    @property
    def last_line(self) -> Text:
        """The last line of the description."""
        return self.paragraphs[-1][-1]

    def is_level(self) -> bool:
        """Tells whether the numbers are in the middle of the row, or at its top if it is broken."""
        first = self.paragraphs[0][0]
        place = first.top
        if not self.is_broken:
            has_details = len(self.paragraphs) > 1
            place = (first.top + self.last_line.top) / 2
            place += MIDDLE if has_details else MIDDLE_OF_NAME
        return is_near(self.numbers.price.top, place, SAME_HEIGHT)


class TablePart(NamedTuple):
    """The table on one page: its headers, and what is below them."""

    headers: Headers
    lines: Lines
    numbers: Sequence[Numbers | None]
    # Where the text of the page can end.
    end: float

    @property
    def body(self) -> Body:
        """What the text can fill."""
        return Body(self.headers.line.bottom, self.end)

    def fits(self, blocks: Sequence[object]) -> bool:
        """Tells whether all lines are descriptions, wrapped at the edge of their column, and as many as the numbers."""
        left = self.headers.description_left
        right = self.headers.description_right
        if len(blocks) != len(self.numbers):
            return False
        are_texts = [is_text(line, left) for line in self.lines]
        are_wrapped = [is_wrapped(paragraph, right) for paragraph in split_paragraphs(self.lines)]
        return all(are_texts) and all(are_wrapped)


@dataclass(slots=True)
class RowFinder:
    """Finds the rows, page by page."""

    parts: Sequence[TablePart]
    rows: list[Row] = field(default_factory=list)

    def is_placed(self, subtotal: Text) -> bool:
        """Finds all rows, and tells whether everything is where it must be, with the totals below them."""
        if not all(map(self._add, self.parts)):
            return False
        are_level = all(row.is_level() for row in self.rows)
        return are_level and self._ends_above(subtotal)

    def _ends_above(self, subtotal: Text) -> bool:
        """Tells whether the totals follow the table, below it or as the first text of the page after it."""
        headers = self.parts[-1].headers.line
        if subtotal.page == headers.page + 1:
            return True
        if self.rows:
            return _is_between(self.rows[-1].last_line, subtotal, ROW_TO_TOTALS)
        return _is_between(headers, subtotal, HEADER_TO_TOTALS)

    def _add(self, part: TablePart) -> bool:
        """Adds the rows of a page, and tells whether each line of it belongs to one."""
        blocks = _split_blocks(part.lines)
        above = part.headers.line
        distances = HEADER_TO_ROW
        if blocks and is_below(above, _first(blocks[0]), HEADER_TO_REST):
            rest = blocks.pop(0)
            if not self._continue(rest):
                return False
            above, distances = rest[-1][-1], ROW_TO_ROW
        if not part.fits(blocks):
            return False
        for paragraphs, numbers in zip(blocks, part.numbers, strict=True):
            if numbers is None or not _is_between(above, _first(paragraphs), distances):
                return False
            row = Row(paragraphs, numbers)
            self.rows.append(row)
            above, distances = row.last_line, ROW_TO_ROW
        return True

    def _continue(self, rest: Sequence[Lines]) -> bool:
        """Adds the rest of a row whose page is full.

        If the page ends in the name, nothing tells whether the rest belongs to the name or to the details.
        """
        row = self.rows[-1] if self.rows else None
        if row is None or len(row.paragraphs) == 1:
            return False
        bodies = {part.headers.line.page: part.body for part in self.parts}
        if not TextFlow(bodies).goes_on(row.last_line, _first(rest), PARAGRAPH):
            return False
        row.paragraphs += rest
        row.is_broken = True
        return True


def find_parts(sheets: Iterable[Sheet], subtotal: Text) -> list[TablePart]:
    """Finds the headers on each page, and what is below them down to the totals or the footer."""
    parts = []
    for sheet in sheets:
        found = filter(None, map(find_headers, sheet.body.lines))
        headers = next(found, None)
        if headers is None:
            continue
        end = subtotal.top if subtotal.page == headers.line.page else inf
        body = sheet.body.within(top=headers.line.bottom, bottom=end)
        lines, rest = split_description(headers, body)
        numbers = [split_numbers(headers, line) for line in rest.lines]
        parts.append(TablePart(headers, lines, numbers, sheet.footer_top - FOOTER_SPACE))
    if not parts:
        message = "The table has no line with its headers"
        raise SchemaError(message)
    return parts


def _split_blocks(lines: Lines) -> list[list[Lines]]:
    """Splits the lines into the descriptions of the rows, and each of them into its paragraphs."""
    paragraphs = split_paragraphs(lines)
    blocks: list[list[Lines]] = [[paragraph] for paragraph in paragraphs[:1]]
    for before, paragraph in pairwise(paragraphs):
        if is_below(before[-1], paragraph[0], PARAGRAPH):
            blocks[-1].append(paragraph)
        else:
            blocks.append([paragraph])
    return blocks


def _first(paragraphs: Sequence[Lines]) -> Text:
    return paragraphs[0][0]


def _is_between(before: Text, after: Text, distances: Distances) -> bool:
    least, most = distances
    distance = after.top - before.top
    return before.page == after.page and least <= distance <= most
