"""Understands the amounts of the layout, such as `-€218.73`. All of them are in the currency of the paid amount."""

import re
from decimal import Decimal
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES, can_stand_for, count_usual_decimals
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.wrapping import is_broken, is_wrapped
from deterministic_parser.schemas.money import SIGN
from deterministic_parser.schemas.sums import (
    PERCENT,
    ZERO,
    ItemAmounts,
    Sums,
    compare,
    count_decimals,
    describe_mismatch,
    is_rounding,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.sums import Mismatch

    Amounts = Mapping[str, Decimal]

# Thousands are always separated.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
# A currency has a symbol and its code behind the number, or only the code in front of it.
WITH_SYMBOL = re.compile(f"(?P<printed>[A-Z]{{0,2}}{SIGN})(?P<number>{NUMBER}) (?P<code>[A-Z]{{3}})")
WITH_CODE = re.compile(f"(?P<printed>(?P<code>[A-Z]{{3}}) )(?P<number>{NUMBER})")


class Currency(NamedTuple):
    """The currency of the receipt."""

    code: str
    # What stands in front of each number, such as a dollar sign.
    printed: str

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount, which always has the decimals of the currency."""
        start = f"-{self.printed}" if text.startswith("-") else self.printed
        number = text.removeprefix(start)
        if number == text or not re.fullmatch(NUMBER, number):
            return None
        amount = Decimal(number.replace(",", ""))
        if count_decimals(amount) != count_usual_decimals(self.code):
            return None
        return -amount if text.startswith("-") else amount

    def parse_charge(self, text: str) -> Decimal | None:
        """Understands an amount that is not negative."""
        return None if text.startswith("-") else self.parse(text)

    def parse_discount(self, text: str) -> Decimal | None:
        """Understands an amount that is taken off."""
        amount = self.parse(text)
        return None if amount is None or amount > 0 else amount


class Paid(NamedTuple):
    """An amount that is printed with the code of its currency."""

    currency: Currency
    amount: Decimal


def parse_paid(text: str) -> Paid | None:
    """Understands an amount with a code, such as `$64.00 USD` or `KWD 43.758`."""
    match = WITH_SYMBOL.fullmatch(text) or WITH_CODE.fullmatch(text)
    if match is None or match["code"] not in CODES:
        return None
    currency = Currency(match["code"], match["printed"])
    amount = currency.parse("".join(match.group("printed", "number")))
    is_clear = can_stand_for(currency.printed.strip(), currency.code)
    return Paid(currency, amount) if is_clear and amount is not None else None


def join_amount(frame: Frame, lines: Lines, width: float) -> str:
    """Joins the lines of an amount that is too long for its column; it is empty if a line had space for the next."""
    texts = [lines[0].text] if lines else []
    for before, after in pairwise(lines):
        # The code of the currency is a word of its own, and a long number is broken at any place.
        is_word = _is_code(before) or _is_code(after)
        fits_not = is_wrapped if is_word else is_broken
        if not fits_not(frame, before, after, width):
            return ""
        texts.append(" " if is_word else "")
        texts.append(after.text)
    return "".join(texts)


def _is_code(line: Text) -> bool:
    return line.text.removeprefix("-").isalpha()


class Coupon(NamedTuple):
    """What a coupon promises, and what it takes off."""

    rate: Decimal | None
    amount: Decimal | None
    discount: Decimal


def find_mistakes(amounts: Amounts, coupon: Coupon | None, decimals: int) -> Iterator[Mismatch]:
    """Describes what does not add up."""
    item = ItemAmounts(None, None, amounts["price"])
    yield from Sums([item], amounts["total"], decimals).find_mistakes(amounts)
    paid, total = amounts["amount_paid"], amounts["total"]
    yield from compare(("The paid amount at the top is", paid), ("the total is", total), decimals)
    if coupon:
        yield from _check_coupon(coupon, amounts["subtotal"], decimals)


def _check_coupon(coupon: Coupon, subtotal: Decimal, decimals: int) -> Iterator[Mismatch]:
    if coupon.amount is None:
        promised = subtotal * PERCENT * (coupon.rate or ZERO)
        is_kept = is_rounding(promised, -coupon.discount, decimals)
    else:
        # Nobody gets more than the price.
        promised = min(coupon.amount, subtotal)
        is_kept = promised == -coupon.discount
    if not is_kept:
        discount = ("the discount is", coupon.discount)
        yield describe_mismatch(("The coupon promises", -promised), discount, decimals)
