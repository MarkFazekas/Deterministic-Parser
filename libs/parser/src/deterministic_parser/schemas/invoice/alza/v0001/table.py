"""Finds the header, the rows and the line of the sum in the table, which can go on on the next pages.

All numbers end at the edge of their column. An amount can be as wide as its column, so the edges split a line, and not
the gaps between the numbers.
"""

from itertools import pairwise, takewhile
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001.check import is_header
from deterministic_parser.schemas.invoice.alza.v0001.codes import AMOUNT
from deterministic_parser.schemas.invoice.alza.v0001.frame import LEFT, follows, is_near, is_text_from, is_text_to

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines

    # The parts of a line by the names of their columns, without the empty ones.
    type Cells = Mapping[str, Text]

NAME_LEFT = 57
# The names of the columns with the right edges of their numbers.
NUMBER_COLUMNS: Mapping[str, float] = MappingProxyType(
    {
        "quantity": 259.5,
        "unit_price": 318.9,
        "net": 378.5,
        "vat": 438,
        "vat_rate": 469.2,
        "gross": 528.7,
        "warranty": 577.3,
    }
)
# Where each column of a row starts.
ROW_STARTS = (0, 55.5, 218, 260.3, 319.5, 379.1, 438.6, 470, 529.2)
# The headers are wider than their numbers.
HEADER_STARTS = (0, 50, 230, 260.3, 319.5, 380, 438.5, 470, 529.2)
COLUMNS = ("code", "name", *NUMBER_COLUMNS)
FIRST_HEADER = 18.5
AFTER_HEADER = ((14.2, 14.2),)
# A name can end with an empty line.
AFTER_ROW = ((11.3, 12), (21.8, 22.5))
AFTER_ROWS = ((21.8, 21.8), (32.3, 32.3))
WITHOUT_ROWS = (24, 24)
TOTAL_RIGHT = 528.6


class Body(NamedTuple):
    """The part of the table on one page."""

    header: Text
    lines: Lines
    # The line of the sum with all lines below it.
    below: Lines


class Table(NamedTuple):
    """The parts of the table."""

    headers: Sequence[Cells]
    # The lines of each row, from its first one on.
    rows: Sequence[Lines]
    # The line of the sum, and all lines below it up to the end of the document.
    total: Text | None
    rest: Lines


def split_line(line: Text, starts: Sequence[float] = ROW_STARTS) -> Cells:
    """Splits a line at the edges of the columns."""
    edges = pairwise((*starts, line.right + 1))
    parts = {}
    for name, (left, right) in zip(COLUMNS, edges, strict=True):
        part = line.within(left=left, right=right)
        if part:
            parts[name] = part
    return parts


def find_table(pages: Sequence[Text], header: Text) -> Table:
    """Finds the table from its first header to the line of the sum."""
    headers: list[Cells] = []
    rows: list[Lines] = []
    for place, body in enumerate(_find_bodies(pages, header), start=1):
        headers.append(split_line(body.header, HEADER_STARTS))
        rows += _group(body.header, body.lines)
        if body.below:
            total, *rest = body.below
            if not _is_below(body, total):
                break
            others = [line for page in pages[place:] for line in page.lines]
            return Table(headers, rows, total, (*rest, *others))
    return Table(headers, rows, None, ())


def is_number_line(line: Text) -> bool:
    """Tells whether a line has a quantity, which only the first line of a row has."""
    return "quantity" in split_line(line)


def _find_bodies(pages: Sequence[Text], header: Text) -> Iterator[Body]:
    """Finds the part of the table on each page.

    On the next page it goes on below another header, which is the first line of that page.
    """
    first, *others = pages
    yield _split_body(header, first.within(top=header.bottom).lines)
    for page in others:
        if not page or not _continues(page.lines[0]):
            return
        repeated, *lines = page.lines
        yield _split_body(repeated, lines)


def _split_body(header: Text, lines: Lines) -> Body:
    """Splits the lines above the one of the sum."""
    are_above = takewhile(lambda line: not _is_total(line), lines)
    count = len(list(are_above))
    return Body(header, lines[:count], lines[count:])


def _continues(line: Text) -> bool:
    return is_header(line) and is_near(line.top, FIRST_HEADER)


def _is_total(line: Text) -> bool:
    """Tells whether a line has a label at the left, and an amount with a currency behind its column."""
    if len(line.cells) != 2:  # noqa: PLR2004 -- the label and the amount
        return False
    label, printed = line.cells
    amount = printed.search(f"^{AMOUNT}")
    if amount is None:
        return False
    return is_text_from(label, LEFT) and is_text_to(amount, TOTAL_RIGHT)


def _group(header: Text, lines: Lines) -> list[Lines]:
    """Groups the lines to rows. A row that does not stand where it must is empty."""
    rows: list[list[Text]] = []
    for line in lines:
        if is_number_line(line) or not rows:
            rows.append([line])
        else:
            rows[-1].append(line)
    ends = [header, *(row[-1] for row in rows)]
    placed: list[Lines] = []
    for above, row in zip(ends, rows, strict=False):
        spans = AFTER_HEADER if above is header else AFTER_ROW
        is_near_above = follows(above, row[0], *spans)
        placed.append(row if is_near_above else ())
    return placed


def _is_below(body: Body, total: Text) -> bool:
    if body.lines:
        return follows(body.lines[-1], total, *AFTER_ROWS)
    return follows(body.header, total, WITHOUT_ROWS)
