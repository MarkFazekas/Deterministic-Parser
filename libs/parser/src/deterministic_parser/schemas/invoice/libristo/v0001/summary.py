"""Understands the VAT summary, whose currency is another one than that of the total in most documents."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.values import (
    ExchangeRate,
    Money,
    parse_exchange_rate,
    parse_money,
    parse_vat_rate,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.closing import Closing

ONE = Decimal(1)


class Converted(NamedTuple):
    """The VAT summary, whose amounts are understood."""

    # The currency within the title.
    title_symbol: Text
    net: Money
    vat: Decimal
    gross: Decimal
    # It is missing if the summary has the currency of the total.
    exchange_rate: ExchangeRate | None

    @property
    def factor(self) -> Decimal:
        """What turns the amounts of the rows into the currency of the summary."""
        return self.exchange_rate.rate if self.exchange_rate else ONE


def understand_summary(closing: Closing, total: Money) -> Converted | None:
    """Understands the summary if its title, its row and the exchange rate name the same currencies."""
    if closing.title is None or not closing.header or not closing.rate:
        return None
    rate, *cells = (cell.text for cell in closing.rate)
    net = parse_money(cells[0])
    if net is None or parse_vat_rate(rate) is None:
        return None
    vat, gross = map(net.parse_same, cells[1:])
    symbol = closing.title.search(rf"(?<!\w){re.escape(net.symbol)}(?!\w)")
    if vat is None or gross is None or symbol is None:
        return None
    exchange_rate = _understand_rate(closing, net, total)
    is_needed = closing.exchange_rate is not None or net.symbol != total.symbol
    if is_needed and exchange_rate is None:
        return None
    return Converted(symbol, net, vat, gross, exchange_rate)


def _understand_rate(closing: Closing, net: Money, total: Money) -> ExchangeRate | None:
    """Understands the exchange rate, if it is one from the currency of the total into that of the summary."""
    printed = closing.exchange_rate
    rate = parse_exchange_rate(printed.text) if printed else None
    if rate is None or net.symbol == total.symbol:
        return None
    is_known = rate.to_symbol == net.symbol and rate.of_symbol == total.symbol
    return rate if is_known else None
