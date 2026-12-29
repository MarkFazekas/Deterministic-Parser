"""Finds the rows on all pages, and the totals below them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import is_near, is_text_to
from deterministic_parser.schemas.invoice.billingo.v0003.amounts import Money, parse_money
from deterministic_parser.schemas.invoice.billingo.v0003.frame import TINY, USUAL
from deterministic_parser.schemas.invoice.billingo.v0003.rows import (
    PageRows,
    find_header,
    find_rows,
    has_same_columns,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.v0003.pages import Page
    from deterministic_parser.schemas.invoice.billingo.v0003.rows import Row

LABEL_RIGHT = 427.3
AMOUNT_RIGHT = 553.2
# Of the last one, which is what tells it from the others.
LARGE = 14.4
# From where the next row would be to the first label, and from one label to the next.
ROWS_TO_TOTALS = 32.1
TOTALS_LINE = 27
TOLERANCE = 1.3
# How much higher the top of an amount is than that of its label.
AMOUNT_RISE = 3.3
# A label and an amount.
CELLS = 2
# The net total and the total.
FEWEST_TOTALS = 2


class Total(NamedTuple):
    """A label with its amount."""

    label: Text
    amount: Text


class Table(NamedTuple):
    """The table with the totals below it."""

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
    def is_whole(self) -> bool:
        """Tells whether every row is found."""
        return all(page.is_whole for page in self.pages)


def find_table(pages: Sequence[Page]) -> Table | None:
    """Finds the table, if it has the totals below it."""
    found = _find_pages(pages)
    if not found:
        return None
    last = found[-1]
    place = last.header.page
    body = pages[place - 1].body
    below = body.within(top=last.end).lines
    after = [line for page in pages[place:] for line in page.body.lines]
    totals = _find_totals(below, last.end)
    if not totals:
        return None
    money = parse_money(totals[-1].amount.text)
    if money is None:
        return None
    rest = below[len(totals) :]
    return Table(money, found, totals, (*rest, *after))


def _find_pages(pages: Sequence[Page]) -> Sequence[PageRows]:
    """Finds the rows below the header and below each repetition of it on the pages directly behind."""
    found: list[PageRows] = []
    headers = [find_header(page.body) for page in pages]
    first = next(filter(None, headers), None)
    for page, header in zip(pages, headers, strict=True):
        if header and first and has_same_columns(first, header):
            found.append(find_rows(page.body, header))
        elif found:
            break
    return found


def _find_totals(lines: Lines, end: float) -> Sequence[Total]:
    """Finds the totals down to the large one, or nothing if that is not there."""
    totals: list[Total] = []
    top = end + ROWS_TO_TOTALS
    for line in lines:
        total = _split_total(line)
        if total is None or not is_near(total.label.top, top, TOLERANCE):
            return ()
        totals.append(total)
        if not is_text_to(total.amount, AMOUNT_RIGHT, USUAL):
            break
        top = total.label.top + TOTALS_LINE
    if len(totals) < FEWEST_TOTALS:
        return ()
    is_ended = is_text_to(totals[-1].amount, AMOUNT_RIGHT, LARGE)
    return totals if is_ended else ()


def _split_total(line: Text) -> Total | None:
    cells = line.cells
    if len(cells) != CELLS:
        return None
    label, amount = cells
    size = LARGE if is_text_to(amount, AMOUNT_RIGHT, LARGE) else USUAL
    is_amount = is_text_to(amount, AMOUNT_RIGHT, size)
    is_level = is_near(label.top - amount.top, AMOUNT_RISE, TOLERANCE)
    if is_amount and is_level and is_text_to(label, LABEL_RIGHT, TINY):
        return Total(label, amount)
    return None
