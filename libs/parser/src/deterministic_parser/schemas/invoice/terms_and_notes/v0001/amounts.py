"""Understands the amounts of the layout, such as `-$125.50`. All of them are in the currency of the last one."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES, can_stand_for, list_possible_decimals
from deterministic_parser.schemas.money import SIGN
from deterministic_parser.schemas.sums import ZERO, Sums, compare, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch

    Amounts = Mapping[str, Decimal]

# Thousands are always separated.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
AMOUNT = re.compile(f"(?P<printed>[A-Z]{{0,2}}{SIGN}|[A-Z]{{3}} )(?P<number>{NUMBER})")
# The currency behind the label of a total, such as "(EUR)".
CODE = r"^\([A-Z]{3}\)"


class Currency(NamedTuple):
    """The currency of the receipt."""

    code: str
    # What stands in front of each number: a sign, or the code and a space.
    printed: str
    decimals: int

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount with the decimals of the currency."""
        price = self.parse_price(text)
        if price is None or count_decimals(price) != self.decimals:
            return None
        return price

    def parse_price(self, text: str) -> Decimal | None:
        """Understands the price of one piece, which can have more decimals."""
        number = text.removeprefix(self.printed)
        price = None if number == text else parse_number(number)
        if price is None or count_decimals(price) < self.decimals:
            return None
        return price

    def parse_discount(self, text: str) -> Decimal | None:
        """Understands an amount that is taken off."""
        number = text.removeprefix("-")
        amount = None if number == text else self.parse(number)
        return None if amount is None else -amount


def parse_number(text: str) -> Decimal | None:
    """Understands a number that is not negative."""
    if re.fullmatch(NUMBER, text) is None:
        return None
    return Decimal(text.replace(",", ""))


def parse_code(text: str) -> str | None:
    """Understands the code of a currency in brackets."""
    code = text.strip("()")
    return code if code in CODES else None


def find_currency(code: str | None, amount: str) -> Currency | None:
    """Finds the currency by its code and an amount, if the two fit."""
    match = AMOUNT.fullmatch(amount)
    if match is None or code is None:
        return None
    printed = match["printed"]
    if not can_stand_for(printed.strip(), code):
        return None
    _, _, fraction = match["number"].partition(".")
    if len(fraction) not in list_possible_decimals(code):
        return None
    return Currency(code, printed, len(fraction))


def find_mistakes(items: Sequence[ItemAmounts], amounts: Amounts, decimals: int) -> Iterator[Mismatch]:
    """Describes what does not add up. Each receipt has a total, a paid amount or both."""
    paid = amounts.get("amount_paid", ZERO)
    total = amounts.get("total", paid)
    sums = Sums(items, total, decimals)
    yield from sums.find_item_mistakes()
    yield from sums.find_mistakes(amounts)
    amount_paid = amounts.get("amount_paid", total)
    yield from compare(("The total is", total), ("the paid amount is", amount_paid), decimals)
