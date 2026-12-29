"""Finds the total above the table, the rows on all pages, and the totals below them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import follows, is_near, is_text, is_text_to
from deterministic_parser.schemas.invoice.billingo.v0001.amounts import Money, parse_money
from deterministic_parser.schemas.invoice.billingo.v0001.frame import SMALL
from deterministic_parser.schemas.invoice.billingo.v0001.rows import (
    PageRows,
    find_header,
    find_rows,
    has_same_columns,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.v0001.pages import Page
    from deterministic_parser.schemas.invoice.billingo.v0001.rows import Row

LARGE = 28.8
LARGE_RIGHT = 558.6
LARGE_TO_HEADER = 41.3
SOME_AMOUNT = "-?[0-9].*$"
LABEL_RIGHT = 413
TOTALS_RIGHT = 558
TOTALS_SIZE = 11.4
# From where the next row would be.
ROWS_TO_TOTALS = 18.8
TOTALS_LINE = 18.7
TOTALS_TOLERANCE = 1.3
# The net total and the total.
FEWEST_TOTALS = 2


class Total(NamedTuple):
    """A label with its amount."""

    label: Text
    amount: Text


class Table(NamedTuple):
    """The table with the totals above and below it."""

    large: Total
    money: Money
    pages: Sequence[PageRows]
    # From the net total to the total.
    totals: Sequence[Total]
    # What stands below the totals, also on later pages.
    rest: Lines

    @property
    def rows(self) -> Sequence[Row]:
        """The rows of all pages."""
        return [row for page in self.pages for row in page.rows]

    @property
    def last(self) -> Text:
        """The lowest line of the totals."""
        return self.totals[-1].amount


def find_table(pages: Sequence[Page]) -> Table | None:
    """Finds the table, if it has the total above it and the totals below it."""
    found = _find_pages(pages)
    if not found:
        return None
    last = found[-1]
    large = _find_large(pages, found[0].header)
    money = parse_money(large.amount.text) if large else None
    below, after = _split_rest(pages, last)
    totals = _find_totals(below, last.end)
    if large is None or money is None or len(totals) < FEWEST_TOTALS:
        return None
    rest = (*below[len(totals) :], *after)
    return Table(large, money, found, totals, rest)


def _split_rest(pages: Sequence[Page], last: PageRows) -> tuple[Lines, Lines]:
    """Returns the lines below the rows, and those of the pages behind them."""
    place = last.header.page
    below = pages[place - 1].body.within(top=last.end)
    after = [line for page in pages[place:] for line in page.body.lines]
    return below.lines, after


def _find_pages(pages: Sequence[Page]) -> Sequence[PageRows]:
    """Finds the rows below the header and below each repetition of it on the pages directly behind."""
    found: list[PageRows] = []
    count = 0
    headers = [find_header(page.body) for page in pages]
    first = next(filter(None, headers), None)
    for page, header in zip(pages, headers, strict=True):
        if header and first and has_same_columns(first, header):
            found.append(find_rows(page.body, header, count))
            count += len(found[-1].rows)
        elif found:
            break
    return found


def _find_large(pages: Sequence[Page], header: Text) -> Total | None:
    """Finds the total in large letters above the header."""
    page = pages[header.page - 1]
    above = page.body.within(bottom=header.top).lines
    line = above[-1] if above else None
    if line is None or not follows(line, header, LARGE_TO_HEADER):
        return None
    amount = line.search(SOME_AMOUNT)
    if amount is None or not is_text_to(amount, LARGE_RIGHT, LARGE):
        return None
    label = line.leave_out(amount)
    return Total(label, amount) if is_text(label, SMALL) else None


def _find_totals(lines: Lines, end: float) -> Sequence[Total]:
    totals: list[Total] = []
    top = end + ROWS_TO_TOTALS
    for line in lines:
        total = _split_total(line)
        if total is None or not is_near(line.top, top, TOTALS_TOLERANCE):
            break
        totals.append(total)
        top = line.top + TOTALS_LINE
    return totals


def _split_total(line: Text) -> Total | None:
    cells = line.cells
    if len(cells) != FEWEST_TOTALS:
        return None
    label, amount = cells
    is_total = is_text_to(label, LABEL_RIGHT, SMALL) and is_text_to(amount, TOTALS_RIGHT, TOTALS_SIZE)
    return Total(label, amount) if is_total else None
