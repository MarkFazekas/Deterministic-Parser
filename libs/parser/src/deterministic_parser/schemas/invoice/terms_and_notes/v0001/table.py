"""Finds the items below the headers of the table, which are repeated on each page."""

from dataclasses import dataclass, field
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.terms_and_notes.v0001.columns import split_name, split_numbers
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import LINE
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.columns import Headers, Numbers
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import Frame

    Lines = Sequence[Text]
    AllHeaders = Sequence[Headers]

# From the top of one line to the top of the next.
HEADER_TO_ROW = 29.25
HEADER_TO_REST = 24
ROW_TO_ROW = 39.75
# The older form has this much more space above the subtotal.
OLD_SPACE = 30
# In the older form, the numbers stand in the middle of the row, which has some space below the name.
OLD_START = -1.5
# The subtotal can start this much lower at the top of a page, because of the space above it.
LOWEST_START = 15


@dataclass(slots=True, eq=False)
class Row:
    """An item."""

    names: list[Text]
    numbers: Numbers
    # Whether it is the first one below the headers. Only then its name can be longer than the page.
    is_first: bool


@dataclass(slots=True)
class PagePart:
    """The headers on a page, and the lines of the names and of the numbers below them."""

    headers: Headers
    names: list[Text] = field(default_factory=list)
    numbers: list[Numbers] = field(default_factory=list)

    def add(self, frame: Frame, line: Text) -> None:
        """Adds a line. What fits in no column is left out, so that it stays a leftover."""
        name, rest = split_name(frame, self.headers, line)
        if name:
            self.names.append(name)
        numbers = split_numbers(frame, self.headers, rest) if rest else None
        if numbers:
            self.numbers.append(numbers)

    def split_names(self, frame: Frame) -> list[list[Text]]:
        """Splits the lines of the names where one does not directly follow another."""
        runs = [self.names[:1]] if self.names else []
        for before, line in pairwise(self.names):
            if frame.is_below(before, line, LINE):
                runs[-1].append(line)
            else:
                runs.append([line])
        return runs


class RowFinder:
    """Puts the items together, page by page."""

    def __init__(self, frame: Frame, headers: AllHeaders, *, is_old: bool) -> None:
        """Takes the headers of all pages, and the form of the receipt."""
        self._rows: list[Row] = []
        self._frame = frame
        self._is_old = is_old
        self._parts = {header.line.page: PagePart(header) for header in headers}
        self._headers = [header.line for header in headers]
        self._last = self._headers[0]
        self._flow = TextFlow.between(self._headers, frame.margins, headers=self._headers)

    def find(self, lines: Lines) -> Sequence[Row]:
        """Finds the items in the lines above the subtotal. If anything is not where it must be, there are none."""
        for line in lines:
            part = self._parts.get(line.page)
            if part and line.top > part.headers.line.top:
                part.add(self._frame, line)
        are_placed = all(map(self._add, self._parts.values()))
        return self._rows if are_placed else ()

    def ends_above(self, subtotal: Text) -> bool:
        """Tells whether the subtotal stands at its place below the last item, or below the headers without one.

        The place depends on the form, so without items this alone tells a mixture of the two.
        """
        space = OLD_SPACE if self._is_old else 0
        is_row = self._last not in self._headers
        distance = ROW_TO_ROW if is_row else HEADER_TO_ROW
        if self._frame.is_below(self._last, subtotal, distance + space):
            return True
        return self._frame.is_first(self._last, subtotal, LOWEST_START + space)

    def _add(self, part: PagePart) -> bool:
        """Adds the items of a page, and tells whether each of them is at its place."""
        runs = part.split_names(self._frame)
        self._last = part.headers.line
        distance = HEADER_TO_ROW
        if runs and self._goes_on(part, runs[0]):
            rest = runs.pop(0)
            self._rows[-1].names += rest
            self._last = rest[-1]
            distance = ROW_TO_ROW
        if len(runs) != len(part.numbers):
            return False
        for names, numbers in zip(runs, part.numbers, strict=True):
            if not self._fits(names, numbers, distance):
                return False
            is_first = self._last == part.headers.line
            self._rows.append(Row(names, numbers, is_first))
            self._last = names[-1]
            distance = ROW_TO_ROW
        return True

    def _goes_on(self, part: PagePart, names: Lines) -> bool:
        """Tells whether the first lines of a page are the rest of the name before them, which has filled its page."""
        if self._is_old or not self._rows:
            return False
        row = self._rows[-1]
        last = row.names[-1]
        first = names[0]
        is_next = self._frame.is_below(part.headers.line, first, HEADER_TO_REST)
        if not is_next or not row.is_first:
            return False
        return self._flow.goes_on(last, first, LINE * self._frame.unit)

    def _fits(self, names: Lines, numbers: Numbers, distance: float) -> bool:
        """Tells whether a row stands at its place, and its numbers at the height that they have in this form."""
        first = names[0]
        place = first.top
        if self._is_old:
            middle = LINE * len(names) / 2
            place += (middle + OLD_START) * self._frame.unit
        is_level = self._frame.is_near(numbers.price.top, place)
        return is_level and self._frame.is_below(self._last, first, distance)
