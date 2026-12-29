"""Finds the sum, the rounding, the amount to pay and the VAT summary below the table, each at its place."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001.codes import (
    AMOUNT,
    parse_all,
    parse_amount,
    parse_money,
    parse_percent,
)
from deterministic_parser.schemas.invoice.alza.v0001.frame import LEFT, follows, is_text, is_text_from, is_text_to
from deterministic_parser.schemas.invoice.alza.v0001.sum_check import RateNumbers

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.codes import Money
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.table import Table

SUM_RIGHT = 528.6
SUMMARY_LEFT = 19.3
AMOUNT_LEFT = 407.1
AMOUNT_RIGHT = 551.1
# From the sum down to the other lines.
TO_SUMMARY = (33.7, 33.7)
TO_ROUNDING = (39, 39.7)
TO_SUMMARY_HEADER = (46.5, 46.5)
TO_TOTAL = (53.2, 53.9)
TO_RATE = (61.2, 62.2)
RATE_LINE = (12, 12.7)
# The heading of the summary, the rounding, the headers of the summary and the amount to pay.
SPANS = (TO_SUMMARY, TO_ROUNDING, TO_SUMMARY_HEADER, TO_TOTAL)
RATE_LEFT = 18.8
NET_RIGHT = 175.8
VAT_RIGHT = 245.3
HEADER_COUNT = 3
SOME_CURRENCY = "[A-Z]{3}(?=:$)"


class Amount(NamedTuple):
    """A label with an amount and a currency."""

    label: Text
    amount: Text
    currency: Text
    money: Money


class RateLine(NamedTuple):
    """The three cells of a line of the VAT summary, and what they say."""

    rate: Text
    net: Text
    vat: Text
    numbers: RateNumbers


class Totals(NamedTuple):
    """All parts between the table and the texts below it."""

    gross: Amount
    rounding: Amount
    total: Amount
    summary: Text
    summary_currency: Text
    summary_headers: Lines
    rates: Sequence[RateLine]
    # The lines below.
    rest: Lines

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label."""
        yield from (self.gross.label, self.rounding.label, self.total.label)
        yield self.summary
        yield from self.summary_headers

    @property
    def last_line(self) -> Text:
        """The lowest line of all parts."""
        lines = [self.total.label, *(line.rate for line in self.rates)]
        return max(lines, key=lambda line: line.top)


def find_totals(table: Table) -> Totals | None:
    """Finds the parts, if each stands where it must and all of them have the same currency."""
    total = table.total
    count = len(SPANS)
    lines = table.rest[:count]
    if total is None or len(lines) < count:
        return None
    amounts = _find_amounts(total, lines) if _are_in_place(total, lines) else []
    currency = lines[0].search(SOME_CURRENCY)
    if not amounts or currency is None:
        return None
    printed = {currency.text, *(amount.currency.text for amount in amounts)}
    is_right = len(printed) == 1 and _is_summary(lines)
    return _make_totals(table, amounts, currency) if is_right else None


def _are_in_place(total: Text, lines: Lines) -> bool:
    pairs = zip(lines, SPANS, strict=True)
    are_near = [follows(total, line, span) for line, span in pairs]
    return all(are_near)


def _find_amounts(total: Text, lines: Lines) -> list[Amount]:
    """Finds the sum, the rounding and the amount to pay, or none if one of them is not understood."""
    amounts = (
        _split_amount(total, LEFT, SUM_RIGHT),
        _split_amount(lines[1], AMOUNT_LEFT, AMOUNT_RIGHT),
        _split_amount(lines[3], AMOUNT_LEFT, AMOUNT_RIGHT),
    )
    found = [amount for amount in amounts if amount]
    return found if len(found) == len(amounts) else []


def _make_totals(table: Table, amounts: Sequence[Amount], currency: Text) -> Totals:
    heading, _, header, _ = table.rest[: len(SPANS)]
    others = table.rest[len(SPANS) :]
    gross, rounding, total = amounts
    rates = _find_rates(gross.label, others)
    return Totals(
        gross=gross,
        rounding=rounding,
        total=total,
        summary=heading.leave_out(currency),
        summary_currency=currency,
        summary_headers=header.cells,
        rates=rates,
        rest=others[len(rates) :],
    )


def _is_summary(lines: Lines) -> bool:
    """Tells whether the heading and the headers of the VAT summary stand at their places."""
    heading, _, header, _ = lines
    cells = header.cells
    if len(cells) != HEADER_COUNT:
        return False
    first, *others = cells
    is_heading = is_text_from(heading, SUMMARY_LEFT) and is_text_from(first, RATE_LEFT)
    return is_heading and all(map(is_text, others))


def _split_amount(line: Text, left: float, right: float) -> Amount | None:
    if len(line.cells) != 2:  # noqa: PLR2004 -- the label and the amount
        return None
    label, printed = line.cells
    money = parse_money(printed.text)
    amount = printed.search(f"^{AMOUNT}")
    if amount is None or money is None:
        return None
    is_amount = is_text(printed) and is_text_to(amount, right)
    if not is_amount or not is_text_from(label, left):
        return None
    return Amount(label, amount, printed.leave_out(amount), money)


def _find_rates(total: Text, lines: Lines) -> list[RateLine]:
    """Finds the lines of the VAT summary, whose first one stands at a distance below the sum."""
    rates: list[RateLine] = []
    above, span = total, TO_RATE
    for line in lines:
        rate = _split_rate(line)
        if rate is None or not follows(above, line, span):
            break
        rates.append(rate)
        above, span = line, RATE_LINE
    return rates


def _split_rate(line: Text) -> RateLine | None:
    if len(line.cells) != HEADER_COUNT:
        return None
    rate, net, vat = line.cells
    are_amounts = is_text_to(net, NET_RIGHT) and is_text_to(vat, VAT_RIGHT)
    percent = parse_percent(rate.text) if is_text_from(rate, RATE_LEFT) else None
    amounts = parse_all(parse_amount, (net.text, vat.text))
    if not are_amounts or percent is None or not amounts:
        return None
    return RateLine(rate, net, vat, RateNumbers(percent, *amounts))
