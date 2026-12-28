"""Finds and reads the lines that end the three tables."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.shift_network.v0001.amounts import parse_amount
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import BLOCK, LABELS
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import (
    BALANCE_DUE,
    OUTSTANDING_BALANCE,
    TOTAL,
    TOTAL_PAYMENTS,
)
from deterministic_parser.schemas.invoice.shift_network.v0001.rows import Currency, TotalRow, cut_total

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.shift_network.v0001.labels import Labels
    from deterministic_parser.schemas.invoice.shift_network.v0001.sections import Section


class Totals(NamedTuple):
    """The totals of the tables."""

    purchases: TotalRow
    payments: TotalRow
    outstanding: TotalRow
    due_now: TotalRow

    @property
    def currency(self) -> Currency:
        """The currency of the total."""
        money = self.purchases.amount.money
        return Currency(money.symbol, money.decimals)

    @property
    def is_telling(self) -> bool:
        """Tells whether the amounts can say what the rows are. The last two may only be exchanged if they are equal."""
        has_total = self.purchases.number != 0
        return has_total and self.outstanding.number == self.due_now.number


def take_totals(frame: Frame, sections: Sequence[Section]) -> Totals:
    """Takes the totals from the ends of the tables."""
    rows = list(_take_rows(frame, sections))
    purchases = rows[0]
    if purchases is None or not purchases.amount.money.is_rounded:
        message = "The total is not as expected"
        raise SchemaError(message)
    found = [row for row in rows if row]
    if len(found) != len(Totals._fields):
        message = "The totals of the payments are not as expected"
        raise SchemaError(message)
    return Totals(*found)


def read_totals(document: Document, labels: Labels, totals: Totals) -> None:
    """Reads the four amounts."""
    rows = (
        ("total", TOTAL),
        ("total_payments", TOTAL_PAYMENTS),
        ("outstanding_balance", OUTSTANDING_BALANCE),
        ("balance_due", BALANCE_DUE),
    )
    for (name, label), row in zip(rows, totals, strict=True):
        is_clear = totals.currency.fits(row.amount.money)
        if is_clear and labels.claim(row.label, label):
            document.data.read(name, row.amount.text, convert=parse_amount)


def _take_rows(frame: Frame, sections: Sequence[Section]) -> Iterator[TotalRow | None]:
    purchases, payments, dues = sections
    yield _take_last(frame, purchases.lines, BLOCK)
    yield _take_last(frame, payments.lines, LABELS)
    due_now = _take_last(frame, dues.lines, LABELS)
    yield _take_last(frame, dues.lines, LABELS)
    yield due_now


def _take_last(frame: Frame, lines: list[Text], start: float) -> TotalRow | None:
    return cut_total(frame, lines.pop(), start) if lines else None
