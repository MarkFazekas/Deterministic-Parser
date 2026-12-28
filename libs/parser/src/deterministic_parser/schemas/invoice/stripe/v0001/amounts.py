"""Understands the amounts of the layout, such as `-$1,234.50`, `KWD 185.737` and `$64.90 USD`."""

import re
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import NamedTuple

from deterministic_parser.schemas.currencies import CODES, count_usual_decimals, find_currency
from deterministic_parser.schemas.sums import count_decimals

# Thousands are always separated.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
# A currency code with a space after it, or a sign with up to two letters before it.
SYMBOL = "(?:[A-Z]{3} |[A-Z]{0,2}[$\u00a2-\u00a5\u20a0-\u20cf])"
# The only sign that is printed behind the number.
LATE_SYMBOL = "Ft"
MONEY = f"-?(?:{SYMBOL}{NUMBER}|{NUMBER}{LATE_SYMBOL})"
FORMS = (
    re.compile(f"(?P<sign>-?)(?P<symbol>{SYMBOL})(?P<number>{NUMBER})(?P<code> [A-Z]{{3}})?"),
    re.compile(f"(?P<sign>-?)(?P<number>{NUMBER})(?P<symbol>{LATE_SYMBOL})(?P<code>)"),
)
PERCENTAGE = re.compile(f"(?P<number>{NUMBER})%")
YEN = "¥"
# The code of the currency is printed only behind the last amount, and only with this sign.
DOLLAR_CODE = "USD"
DOLLAR = ("$", DOLLAR_CODE)
# Symbols of a single currency that the shared list does not have.
OWN_SYMBOLS = MappingProxyType({LATE_SYMBOL: "HUF", "S$": "SGD"})
USUAL_DECIMALS = 2


class Money(NamedTuple):
    """The parts of a printed amount."""

    symbol: str
    number: Decimal
    code: str


@dataclass(frozen=True, slots=True)
class Currency:
    """The currency of the document, as its last amount shows it."""

    symbol: str
    # What says which currency it is: the code behind the amount, or else the symbol.
    printed: str

    @property
    def decimals(self) -> int:
        """The number of decimals of a rounded amount."""
        code = find_currency(self.printed)
        if code:
            return count_usual_decimals(code)
        return 0 if self.symbol == YEN else USUAL_DECIMALS

    def parse_price(self, text: str) -> Decimal | None:
        """Understands a unit price, which can have more decimals than a rounded amount."""
        money = _parse_money(text)
        if money is None or money.code or money.symbol != self.symbol:
            return None
        has_decimals = count_decimals(money.number) >= self.decimals
        return money.number if has_decimals else None

    def parse_amount(self, text: str) -> Decimal | None:
        """Understands a rounded amount, so `$1.234` is not clear."""
        amount = self.parse_price(text)
        if amount is None:
            return None
        is_rounded = count_decimals(amount) == self.decimals
        return amount if is_rounded else None

    def parse_last(self, text: str) -> Decimal | None:
        """Understands the last amount, which may have the code of the currency behind it."""
        return self.parse_amount(drop_code(text))


def drop_code(amount: str) -> str:
    """Leaves out the code of the currency behind an amount."""
    before, _, code = amount.rpartition(" ")
    return before if code == DOLLAR_CODE else amount


def find_document_currency(text: str) -> Currency | None:
    """Understands the currency of the last amount of the totals, which may have the code of the currency behind it."""
    money = _parse_money(text)
    if money is None:
        return None
    symbol, _, code = money
    printed = code or OWN_SYMBOLS.get(symbol, symbol)
    has_right_code = not code or (symbol, code) == DOLLAR
    is_unknown = printed.isalpha() and printed not in CODES
    if is_unknown or not has_right_code:
        return None
    return Currency(symbol, printed)


def parse_number(text: str) -> Decimal | None:
    """Understands a number such as `1,249.5`."""
    if re.fullmatch(NUMBER, text) is None:
        return None
    return Decimal(text.replace(",", ""))


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `8.25%`."""
    match = PERCENTAGE.fullmatch(text)
    return parse_number(match["number"]) if match else None


def _parse_money(text: str) -> Money | None:
    matches = (form.fullmatch(text) for form in FORMS)
    match = next(filter(None, matches), None)
    if match is None:
        return None
    digits = match["number"].replace(",", "")
    number = Decimal(match["sign"] + digits)
    code = match["code"] or ""
    return Money(match["symbol"].strip(), number, code.strip())
