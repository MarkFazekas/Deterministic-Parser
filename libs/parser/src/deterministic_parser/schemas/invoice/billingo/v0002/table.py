"""Finds the rows of the table on all pages, and the totals below them."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import follows, is_near, is_text, is_wrapped, join
from deterministic_parser.schemas.invoice.billingo.v0002.amounts import Money, parse_money
from deterministic_parser.schemas.invoice.billingo.v0002.frame import TINY, USUAL
from deterministic_parser.schemas.invoice.billingo.v0002.rows import (
    PageRows,
    find_header,
    find_rows,
    has_same_columns,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.v0002.pages import Page
    from deterministic_parser.schemas.invoice.billingo.v0002.rows import Row

LABEL_RIGHT = 441.7
AMOUNT_RIGHT = 558
TOTALS_EDGE = 1.1
# Only the last amount is as large as this, so its place and its size say that it is the total.
LARGE = 14.4
# From where the next row would be to the first label, and from one label to the next.
ROWS_TO_TOTALS = 31
TOTALS_LINE = 19.8
TOTALS_TOLERANCE = 1.3
# How much higher than its label the top of an amount is.
AMOUNT_RISE = 1.1
LARGE_RISE = 3.1
RISE_TOLERANCE = 0.8
# A currency without space beside the total stands on the next line.
TOTAL_WIDTH = 115
CURRENCY_LINE = 16.5


class Total(NamedTuple):
    """A label with its amount."""

    label: Text
    amount: Text

    def has_amount(self, size: float, rise: float) -> bool:
        """Tells whether the label is at its edge, with an amount of this size beside it."""
        distance = self.label.top - self.amount.top
        is_label = _ends_at(self.label, LABEL_RIGHT, TINY)
        is_amount = _ends_at(self.amount, AMOUNT_RIGHT, size)
        return is_label and is_amount and is_near(distance, rise, RISE_TOLERANCE)


class Table(NamedTuple):
    """The table with the totals below it."""

    money: Money
    pages: Sequence[PageRows]
    # From the net total to the total.
    totals: Sequence[Total]
    # The currency, if it is below the amount of the total.
    currency: Text | None
    # What stands below the totals on their page.
    rest: Lines

    @property
    def rows(self) -> Sequence[Row]:
        """The rows of all pages."""
        return [row for page in self.pages for row in page.rows]

    @property
    def last(self) -> Text:
        """The label of the total, which is the lowest one."""
        return self.totals[-1].label


def find_table(pages: Sequence[Page]) -> Table | None:
    """Finds the table, if it has the net total and the total below it."""
    found = _find_pages(pages)
    if not found:
        return None
    below = _take_below(pages, found[-1])
    totals = _find_totals(below, found[-1].end)
    if not totals:
        return None
    amount = totals[-1].amount
    rest = below.within(top=amount.bottom).lines
    currency = _take_currency(amount, rest)
    money = _parse_total(amount, currency)
    if money is None:
        return None
    others = rest[1:] if currency else rest
    return Table(money, found, totals, currency, others)


def _parse_total(amount: Text, currency: Text | None) -> Money | None:
    printed = filter(None, (amount, currency))
    return parse_money(join(printed, " "))


def _take_below(pages: Sequence[Page], last: PageRows) -> Text:
    """Takes what is below the last row, on its page."""
    body = pages[last.header.page - 1].body
    return body.within(top=last.end)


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


def _find_totals(below: Text, end: float) -> Sequence[Total]:
    """Finds the lines from the net total to the total, or nothing if one of them is something else."""
    left, right = below.cut_after(LABEL_RIGHT)
    totals: list[Total] = []
    for pair in zip(left.lines, right.lines, strict=False):
        totals.append(Total(*pair))
        if totals[-1].has_amount(LARGE, LARGE_RISE):
            return totals if _are_in_place(totals, end + ROWS_TO_TOTALS) else ()
    return ()


def _are_in_place(totals: Sequence[Total], top: float) -> bool:
    """Tells whether the lines above the total are usual ones, and all stand below each other without a gap."""
    others = totals[:-1]
    labels = [line.label for line in totals]
    if not others or not is_near(labels[0].top, top, TOTALS_TOLERANCE):
        return False
    are_usual = all(other.has_amount(USUAL, AMOUNT_RISE) for other in others)
    are_near = all(_is_next(*pair) for pair in pairwise(labels))
    return are_usual and are_near


def _take_currency(amount: Text, rest: Lines) -> Text | None:
    """Takes the line directly below the total, if it had no space beside it."""
    line = next(iter(rest), None)
    if line is None or not _ends_at(line, AMOUNT_RIGHT, LARGE):
        return None
    is_below = follows(amount, line, CURRENCY_LINE)
    return line if is_below and is_wrapped(amount, line, TOTAL_WIDTH) else None


def _ends_at(text: Text, right: float, size: float) -> bool:
    return is_text(text, size) and is_near(text.right, right, TOTALS_EDGE)


def _is_next(before: Text, after: Text) -> bool:
    return follows(before, after, TOTALS_LINE, tolerance=TOTALS_TOLERANCE)
