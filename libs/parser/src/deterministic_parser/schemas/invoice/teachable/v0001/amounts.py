"""Understands the amounts of the receipt, such as `$1,249.60`, `$81`, `-¥333` and `KWD 0.001`."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import count_usual_decimals
from deterministic_parser.schemas.money import parse_money
from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, compare, count_decimals, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping
    from decimal import Decimal

    from deterministic_parser.schemas.sums import Mismatch

# Only the discount can be missing.
REQUIRED = frozenset(("price", "subtotal", "tax", "total"))


def parse_amount(text: str, symbol: str, currency: str) -> Decimal | None:
    """Understands an amount that is not negative.

    It starts with the symbol of the total, and has either all decimals of the currency or none.
    """
    money = parse_money(text)
    if money is None or money.symbol != symbol:
        return None
    allowed = (0, count_usual_decimals(currency))
    is_usual = text.startswith(symbol) and "-" not in text
    return money.amount if is_usual and count_decimals(money.amount) in allowed else None


def parse_discount(text: str, symbol: str, currency: str) -> Decimal | None:
    """Understands a discount, which has a minus sign before the symbol."""
    if not text.startswith("-"):
        return None
    amount = parse_amount(text.removeprefix("-"), symbol, currency)
    return None if amount is None else -amount


def find_mistakes(numbers: Mapping[str, Decimal | None]) -> Iterator[Mismatch]:
    """Describes what does not add up. An amount that is not read is no zero, so nothing is said about the sums then."""
    pairs = numbers.items()
    clear = {name: number for name, number in pairs if number is not None}
    unread = numbers.keys() - clear.keys()
    if unread <= {"tax_rate"} and clear.keys() >= REQUIRED:
        yield from _check_sums(clear)


def _check_sums(numbers: Mapping[str, Decimal]) -> Iterator[Mismatch]:
    subtotal, total = numbers["subtotal"], numbers["total"]
    tax = numbers["tax"]
    reduced = numbers["price"] + numbers.get("discount", ZERO)
    # Each amount has all decimals of the currency or none.
    decimals = max(map(count_decimals, (reduced, subtotal, tax, total)))
    yield from compare(("The price and the discount add up to", reduced), ("the subtotal is", subtotal), decimals)
    yield from compare(("The subtotal and the tax add up to", subtotal + tax), ("the total is", total), decimals)
    rate = numbers.get("tax_rate")
    if rate is not None and not _agrees(tax, subtotal, rate):
        exact = ("The tax rate of the subtotal gives", subtotal * rate * PERCENT)
        yield describe_mismatch(exact, ("the tax is", tax), decimals)


def _agrees(tax: Decimal, subtotal: Decimal, rate: Decimal) -> bool:
    """Tells whether a tax is the rate of the subtotal. Both of them may be rounded."""
    difference = abs(tax - subtotal * rate * PERCENT)
    from_rate = HALF.scaleb(-count_decimals(rate)) * PERCENT * subtotal
    return difference - from_rate <= HALF.scaleb(-count_decimals(tax))
