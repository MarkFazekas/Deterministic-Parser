"""Understands the amounts of the receipt, such as `$1,249.60`, `$64`, `-¥333` and `KWD 0.001`."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import THREE_DECIMALS, find_currency
from deterministic_parser.schemas.money import parse_money
from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping
    from decimal import Decimal

# spell-checker:disable -- currency codes are no words
WHOLE = frozenset(
    (
        *("BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW"),
        *("PYG", "RWF", "UGX", "VND", "VUV", "XAF", "XOF", "XPF"),
    )
)
# Symbols that several currencies use. The label of the total has the code, so a symbol only has to fit it.
SHARED_SYMBOLS: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        "$": frozenset(("AUD", "CAD", "HKD", "MXN", "NZD", "SGD", "USD")),
        "¥": frozenset(("CNY", "JPY")),
        "£": frozenset(("GBP",)),
    }
)
# spell-checker:enable
USUAL_DECIMALS = 2


def fits_currency(symbol: str, currency: str) -> bool:
    """Tells whether a symbol can stand for a currency."""
    possible = SHARED_SYMBOLS.get(symbol, ())
    return find_currency(symbol) == currency or currency in possible


def parse_amount(text: str, symbol: str, currency: str) -> Decimal | None:
    """Understands an amount that is not negative.

    It starts with the symbol of the total, and has either all decimals of the currency or none.
    """
    money = parse_money(text)
    if money is None or money.symbol != symbol:
        return None
    allowed = (0, _find_decimals(currency))
    is_usual = text.startswith(symbol) and "-" not in text
    return money.amount if is_usual and count_decimals(money.amount) in allowed else None


def parse_discount(text: str, symbol: str, currency: str) -> Decimal | None:
    """Understands a discount, which has a minus sign before the symbol."""
    if not text.startswith("-"):
        return None
    amount = parse_amount(text.removeprefix("-"), symbol, currency)
    return None if amount is None else -amount


def find_mistakes(numbers: Mapping[str, Decimal | None]) -> Iterator[str]:
    """Describes what does not add up. A missing row counts as zero."""
    subtotal = numbers.get("subtotal") or ZERO
    tax = numbers.get("tax") or ZERO
    price = numbers.get("price") or ZERO
    if price + (numbers.get("discount") or ZERO) != subtotal:
        yield "The price and the discount do not add up to the subtotal."
    if subtotal + tax != numbers.get("total"):
        yield "The subtotal and the tax do not add up to the total."
    rate = numbers.get("tax_rate")
    if rate is not None and not _agrees(tax, subtotal, rate):
        yield "The tax is not the tax rate of the subtotal."


def _agrees(tax: Decimal, subtotal: Decimal, rate: Decimal) -> bool:
    """Tells whether a tax is the rate of the subtotal. Both of them may be rounded."""
    difference = abs(tax - subtotal * rate * PERCENT)
    from_rate = HALF.scaleb(-count_decimals(rate)) * PERCENT * subtotal
    return difference - from_rate <= HALF.scaleb(-count_decimals(tax))


def _find_decimals(currency: str) -> int:
    if currency in WHOLE:
        return 0
    return 3 if currency in THREE_DECIMALS else USUAL_DECIMALS
