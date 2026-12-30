"""Finds the summary below the table, whose places all follow from that of the total."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.frame import (
    LARGE,
    LEFT,
    RATE,
    SMALL,
    TOTAL,
    USUAL,
    find_left,
    find_right,
    is_between,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

LABEL_LEFT = 286.8
AMOUNT_RIGHT = 542.4
TITLE_LEFT = 47.8
RATE_LEFT = 49.25
RIGHTS = (137.55, 179.65, 240.75)
# Between the note and the labels of the totals.
NOTE_RIGHT = 270
NEXT_NOTE = (8.1, 9.6)

# From the top of the total.
TO_TITLE = -35.1
TO_HEADER = -5.1
TO_RATE = 11.5
TO_PAID = 32.45
TO_DUE = 47.45
TO_EXCHANGE_DATE = 67.6
TO_EXCHANGE_RATE = 82.7
TO_NOTE = 34.15


class Pair(NamedTuple):
    """A label and the amount at the right edge."""

    label: Text
    amount: Text


class Closing(NamedTuple):
    """The parts of the summary. Of these an order has only the total."""

    total: Pair
    title: Text | None
    # Four labels and four values, or none if one of them is missing.
    header: Sequence[Text]
    rate: Sequence[Text]
    note: Sequence[Text]
    paid: Pair | None
    due: Pair | None
    exchange_date: Text | None
    exchange_rate: Text | None

    @property
    def top(self) -> float:
        """The end of the table."""
        return self.title.top if self.title else self.total.label.top

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels, without those in which a value stands."""
        yield from self.header
        for pair in filter(None, (self.total, self.paid, self.due)):
            yield pair.label


def find_closing(page: Text) -> Closing | None:
    """Finds the summary of a page by the large total."""
    cells = page.cells
    labels = [cell for cell in cells if starts_at(cell, LABEL_LEFT, TOTAL)]
    for label in labels:
        top = label.top
        total = _find_pair(cells, top, TOTAL)
        if total:
            return Closing(
                total=total,
                title=find_left(cells, TITLE_LEFT, top + TO_TITLE, LARGE),
                header=_find_row(cells, top + TO_HEADER, SMALL),
                rate=_find_row(cells, top + TO_RATE, USUAL),
                note=_find_note(page, top + TO_NOTE),
                paid=_find_pair(cells, top + TO_PAID, LARGE),
                due=_find_pair(cells, top + TO_DUE, LARGE),
                exchange_date=find_right(cells, AMOUNT_RIGHT, top + TO_EXCHANGE_DATE, RATE),
                exchange_rate=find_right(cells, AMOUNT_RIGHT, top + TO_EXCHANGE_RATE, RATE),
            )
    return None


def _find_pair(cells: Sequence[Text], top: float, size: float) -> Pair | None:
    label = find_left(cells, LABEL_LEFT, top, size)
    amount = find_right(cells, AMOUNT_RIGHT, top, size)
    return Pair(label, amount) if label and amount else None


def _find_row(cells: Sequence[Text], top: float, size: float) -> Sequence[Text]:
    first = find_left(cells, RATE_LEFT, top, size)
    others = [find_right(cells, right, top, size) for right in RIGHTS]
    row = [cell for cell in (first, *others) if cell]
    return row if len(row) == len(RIGHTS) + 1 else ()


def _find_note(page: Text, top: float) -> Sequence[Text]:
    """Finds the lines of the note, or none if one of them does not follow the line above it."""
    column = page.within(top=top - 1).take_column_lines(right=NOTE_RIGHT)
    lines = [line for line in column if starts_at(line, LEFT)]
    tops = [line.top for line in lines]
    if not tops or abs(tops[0] - top) > 1:
        return ()
    distances = [after - before for before, after in pairwise(tops)]
    return lines if all(is_between(distance, NEXT_NOTE) for distance in distances) else ()
