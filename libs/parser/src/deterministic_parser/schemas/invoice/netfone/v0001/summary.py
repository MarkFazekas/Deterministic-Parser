"""Finds the summary below the items: the rounding, the totals, the tax summary and the amount to pay.

All of it stands on one page, and each line has its distance from the one above it.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.frame import (
    BASE_RIGHT,
    PAYABLE,
    RATE_LEFT,
    TABLE,
    TEXT_LEFT,
    TEXT_RIGHT,
    VAT_LABEL_LEFT,
    ends_at,
    follows,
    starts_at,
)
from deterministic_parser.schemas.invoice.netfone.v0001.rows import ROUNDING, TOTAL

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.netfone.v0001.rows import Row

# From the top of a line to the top of the next one.
TO_NET = 13.3
TO_HEADING = 13.2
TO_FIRST_RATE = 10.5
TO_RATE = 9
FROM_RATE = 13
# If there is no rate.
FROM_HEADING = 15
TO_WORDS = 11.95
TO_PAYABLE = 15.2
PERCENT = "^[0-9]+(?:,[0-9]+)?%"
RATE_CELLS = 4


class Pair(NamedTuple):
    """A label, and an amount at the right edge."""

    label: Text
    amount: Text


class Rate(NamedTuple):
    """A line of the tax summary."""

    rate: Text
    base_label: Text
    base: Text
    vat_label: Text
    vat: Text


class Summary(NamedTuple):
    """All lines from the rounding to the amount to pay."""

    rounding: Row | None
    total: Row
    net: Pair
    heading: Text
    rates: Sequence[Rate]
    gross: Pair
    words: Text
    payable: Pair

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels, but not that of the totals, which is the same in many languages."""
        if self.rounding:
            yield self.rounding.name
        yield self.heading
        for pair in (self.net, self.gross, self.payable):
            yield pair.label
        for rate in self.rates:
            yield from (rate.base_label, rate.vat_label)


class _Lines:
    """The lines below the totals, of which each is taken only at its distance from the last one."""

    def __init__(self, last: Text, lines: Sequence[Text]) -> None:
        self._last = last
        self._lines = [line for line in lines if line.top > last.top]

    def take(self, distance: float) -> Text | None:
        """Takes the next line."""
        line = self._lines[0] if self._lines else None
        if line is None or not follows(self._last, line, distance):
            return None
        self._last = line
        self._lines = self._lines[1:]
        return line

    def take_pair(self, distance: float, size: float = TABLE) -> Pair | None:
        """Takes a line with a label and an amount."""
        line = self.take(distance)
        cells = line.cells if line else ()
        if len(cells) != len(Pair._fields):
            return None
        pair = Pair(*cells)
        label, amount = pair
        are_placed = starts_at(label, TEXT_LEFT, size) and ends_at(amount, TEXT_RIGHT, size)
        has_number = label.search("[0-9]") is not None
        return pair if are_placed and not has_number else None

    def take_rates(self) -> Sequence[Rate]:
        """Takes the lines of the tax summary up to the first one that is none."""
        rates: list[Rate] = []
        while self._lines and self._lines[0].left > TEXT_LEFT + TABLE:
            line = self.take(TO_RATE if rates else TO_FIRST_RATE)
            rate = _split_rate(line) if line else None
            if rate is None:
                break
            rates.append(rate)
        return rates


def find_summary(rows: Sequence[Row], lines: Sequence[Text]) -> Summary | None:
    """Finds the summary from the row with the totals on, or nothing if a part of it is missing."""
    start = [row for row in rows if row.is_summary]
    if [row.kind for row in start] not in ([TOTAL], [ROUNDING, TOTAL]):
        return None
    total = start[-1]
    below = _Lines(total.name, lines)
    net = below.take_pair(TO_NET)
    heading = below.take(TO_HEADING)
    rates = below.take_rates()
    gross = below.take_pair(FROM_RATE if rates else FROM_HEADING)
    words = below.take(TO_WORDS)
    payable = below.take_pair(TO_PAYABLE, PAYABLE)
    if net is None or gross is None or payable is None:
        return None
    if heading is None or not starts_at(heading, TEXT_LEFT):
        return None
    if words is None or not ends_at(words, TEXT_RIGHT):
        return None
    rounding = start[0] if len(start) > 1 else None
    return Summary(rounding, total, net, heading, rates, gross, words, payable)


def _split_rate(line: Text) -> Rate | None:
    """Splits a line such as "8% tax base   5 780Ft   Tax value   462"."""
    if len(line.cells) != RATE_CELLS:
        return None
    first, base, vat_label, vat = line.cells
    rate = first.search(PERCENT)
    label = first.leave_out(rate) if rate else None
    if not rate or not label or label.search("[0-9]"):
        return None
    are_placed = starts_at(first, RATE_LEFT) and starts_at(vat_label, VAT_LABEL_LEFT)
    are_aligned = ends_at(base, BASE_RIGHT) and ends_at(vat, TEXT_RIGHT)
    return Rate(rate, label, base, vat_label, vat) if are_placed and are_aligned else None
