"""Finds what stands below the table: the sums, the VAT of each rate, the amount to pay, a sentence and a comment."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import parse_rate, parse_total
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import (
    AMOUNTS,
    COLUMNS,
    NAME,
    VAT,
    split_line,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    HEADING,
    LEFT,
    RATE_SIZE,
    TINY,
    USUAL,
    ends_at,
    follows,
    has_size,
    is_text,
    is_text_to,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.cells import Cells
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.table import Table

# From the top of one line to the top of the next. A note below the last row adds to it, and a table without rows too.
ROW_TO_SUMS = 23.4
NOTE_TO_SUMS = 27.2
SUMS_TO_RATE = (15.5, 13.2)
RATE_LINE = 11
RATE_TO_TOTAL = (38.1, 36.8)
TOTAL_LINE = 20.6
TOTAL_TO_SENTENCE = 19.5
TOTAL_RIGHT = 559.2
SENTENCE_RIGHT = 560.8
VAT_COLUMN = COLUMNS.index(VAT)
SOME_AMOUNT = r"(?<=: )-?[0-9][0-9 ,]*$"
SOME_RATE = r"[0-9]+(?:,[0-9]+)? ?%(?=:$)"


class RateLine(NamedTuple):
    """The VAT of a rate or a code."""

    # With its colon.
    label: Text
    amount: Text

    @property
    def percentage(self) -> Text | None:
        """The rate in the label, if it is no code."""
        return self.label.search(SOME_RATE)

    @property
    def words(self) -> Text:
        """The label without the rate."""
        return self.label.leave_out(self.percentage) if self.percentage else self.label

    @property
    def rate(self) -> Decimal | None:
        """The number of the rate."""
        return parse_rate(self.percentage.text) if self.percentage else None


class Totals(NamedTuple):
    """All parts below the table."""

    sums: Cells
    rates: Sequence[RateLine]
    label: Text
    amount: Text
    money: Money
    sentence: Text | None
    comment: Lines

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label."""
        yield self.sums[NAME]
        yield from (rate.words for rate in self.rates)
        yield self.label
        if self.sentence:
            yield self.sentence


def find_totals(table: Table, header: Text) -> Totals | None:
    """Finds the parts, if each stands where it must."""
    sums = _find_sums(table, header)
    if sums is None:
        return None
    rates = _find_rates(table.rest, header.cells[VAT_COLUMN].right)
    above = rates[-1].label if rates else table.rest[0]
    start = len(rates) + 1
    total = _find_total(above, table.rest[start:])
    if total is None:
        return None
    label, amount, *below = total
    money = parse_total(amount.text)
    if money is None:
        return None
    sentence = below.pop(0) if _has_sentence(amount, below) else None
    return Totals(sums, rates, label, amount, money, sentence, below)


def _find_sums(table: Table, header: Text) -> Cells | None:
    """Finds the label and the amounts of the sums."""
    if not table.rest or not _is_below(table, table.rest[0]):
        return None
    cells = split_line(table.rest[0], header) or {}
    return cells if set(cells) == {NAME, *AMOUNTS} else None


def _is_below(table: Table, line: Text) -> bool:
    """Tells whether a line stands where the sums must."""
    is_below_row = table.above not in table.headers and has_size(table.above, USUAL)
    return follows(table.above, line, ROW_TO_SUMS if is_below_row else NOTE_TO_SUMS)


def _find_rates(rest: Lines, edge: float) -> list[RateLine]:
    """Finds the lines below the sums, which are the first line."""
    above, *lines = rest
    rates: list[RateLine] = []
    distances: Sequence[float] = SUMS_TO_RATE
    for line in lines:
        rate = _split_rate(line)
        is_in_place = ends_at(line, edge) and follows(above, line, *distances)
        if rate is None or not is_in_place:
            break
        rates.append(rate)
        above, distances = line, (RATE_LINE,)
    return rates


def _split_rate(line: Text) -> RateLine | None:
    amount = line.search(SOME_AMOUNT)
    if amount is None or not has_size(line, RATE_SIZE):
        return None
    label = line.leave_out(amount)
    are_texts = is_text(label, RATE_SIZE) and is_text(amount, RATE_SIZE)
    return RateLine(label, amount) if are_texts else None


def _find_total(above: Text, lines: Lines) -> Lines | None:
    """Returns the lines if the first ones are the label of the total and its amount."""
    pair = lines[:2]
    is_pair = len(pair) == 2  # noqa: PLR2004 -- a pair
    if not is_pair or not follows(above, pair[0], *RATE_TO_TOTAL):
        return None
    label, amount = pair
    are_texts = [is_text_to(line, TOTAL_RIGHT, HEADING) for line in pair]
    return lines if all(are_texts) and follows(label, amount, TOTAL_LINE) else None


def _has_sentence(amount: Text, below: Lines) -> bool:
    if not below or starts_at(below[0], LEFT):
        return False
    sentence = below[0]
    return is_text_to(sentence, SENTENCE_RIGHT, TINY) and follows(amount, sentence, TOTAL_TO_SENTENCE)
