"""Cuts the rows of the tables, which all end with an amount."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.shift_network.v0001.amounts import LAST_AMOUNT, Money, parse_money
from deterministic_parser.schemas.invoice.shift_network.v0001.frame import END

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame


class Amount(NamedTuple):
    """An amount at the end of a line, and what stands before it."""

    before: Text
    text: Text
    money: Money


class Currency(NamedTuple):
    """The currency of the document, as it is printed in the total, and the decimals of its amounts."""

    symbol: str
    decimals: int

    def fits(self, money: Money) -> bool:
        """Tells whether an amount is in this currency and rounded in the same way."""
        return money.symbol == self.symbol and money.decimals == self.decimals

    def fits_price(self, money: Money) -> bool:
        """Tells whether a unit price is in this currency. It may have more decimals."""
        return money.symbol == self.symbol and money.decimals >= self.decimals


class TotalRow(NamedTuple):
    """A line with only a label and an amount."""

    label: Text
    amount: Amount

    @property
    def number(self) -> Decimal:
        """The amount without its currency."""
        return self.amount.money.amount


def cut_amount(frame: Frame, line: Text, end: float) -> Amount | None:
    """Cuts a line before its last amount, if that ends at this edge."""
    text = line.search(LAST_AMOUNT)
    if text is None or not frame.is_same(text.right, end):
        return None
    money = parse_money(text.text)
    if money is None or not frame.is_single(text):
        return None
    return Amount(line.within(right=text.left), text, money)


def cut_total(frame: Frame, line: Text, start: float) -> TotalRow | None:
    """Cuts a line that has only a label, which starts at this place, and an amount."""
    amount = cut_amount(frame, line, frame.place(END))
    if amount is None or not amount.before:
        return None
    is_label = frame.is_text(amount.before, start)
    return TotalRow(amount.before, amount) if is_label else None
