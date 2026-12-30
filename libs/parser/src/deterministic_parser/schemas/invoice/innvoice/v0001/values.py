"""Understands the numbers, the dates and the codes of the layout, each only in the form that it prints."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import find_currency, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.money import SYMBOL
from deterministic_parser.schemas.sums import ZERO, count_decimals

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date

# Such as "12 640,50". The originals have no negative one, so a minus is not read.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?: [0-9]{3})*)(?:,[0-9]{1,6})?"
MONEY = re.compile(f"(?P<number>{NUMBER}) (?P<symbol>{SYMBOL})")
CURRENCY = re.compile(r"[A-Z]{3}|\W")
RATE = re.compile("(?P<rate>(?:0|[1-9][0-9]{0,2})(?:,[0-9]{1,6})?) %")
# A code that says why there is no VAT.
CODE = re.compile(r"0% - (?P<code>[^\W\d_][\w.-]*)")
DATE = "(?P<year>[0-9]{4})[.](?P<month>[0-9]{2})[.](?P<day>[0-9]{2})[.]"
ANY_DATE = r"[0-9]{1,4}([./-])[0-9]{1,2}\1[0-9]{1,4}[.]?"
DOCUMENT_NUMBER = r"(?=.*[0-9])[^\W_]+(?:[-/][^\W_]+)*"
# Those of the originals and the samples. Another one is read with a warning.
PROFORMA_FORM = "[0-9]{9}"
USUAL_NUMBER = f"[0-9]{{4}}/[0-9]{{6}}|{PROFORMA_FORM}"
# A unit price has at least two decimals, whatever the currency is.
PRICE_DECIMALS = 2
# If the currency is not certain.
USUAL_DECIMALS = (0, 2)
WHOLE = 100


class Rate(NamedTuple):
    """A rate in percent, and the code that says why it is zero."""

    rate: Decimal
    code: str | None = None

    def __str__(self) -> str:
        """Names it in a message."""
        return self.code or f"{self.rate} %"


class Money(NamedTuple):
    """The amount payable with its currency as it is printed, which tells the decimals of all other amounts."""

    amount: Decimal
    symbol: str

    @property
    def decimals(self) -> int:
        """The number of decimals that every amount of the document has, but not the unit prices."""
        return count_decimals(self.amount)

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount of an item, which has no currency."""
        number = parse_number(text)
        if number is None or count_decimals(number) != self.decimals:
            return None
        return number

    def parse_with_symbol(self, text: str) -> Decimal | None:
        """Understands an amount with the same currency behind it."""
        match = MONEY.fullmatch(text)
        if match is None or match["symbol"] != self.symbol:
            return None
        return self.parse(match["number"])


def parse_total(text: str) -> Money | None:
    """Understands the amount payable, if its currency can have its number of decimals."""
    match = MONEY.fullmatch(text)
    amount = parse_number(match["number"]) if match else None
    if match is None or amount is None:
        return None
    money = Money(amount, match["symbol"])
    return money if money.decimals in _list_decimals(money.symbol) else None


def parse_number(text: str) -> Decimal | None:
    """Understands a number without a unit, such as a quantity."""
    if re.fullmatch(NUMBER, text) is None:
        return None
    return Decimal(text.replace(" ", "").replace(",", "."))


def parse_unit_price(text: str) -> Decimal | None:
    """Understands a unit price."""
    number = parse_number(text)
    return number if number is not None and count_decimals(number) >= PRICE_DECIMALS else None


def parse_rate(text: str) -> Rate | None:
    """Understands a rate such as "5,5 %", or a code such as "0% - KTX"."""
    code = CODE.fullmatch(text)
    if code:
        return Rate(ZERO, code["code"])
    match = RATE.fullmatch(text)
    rate = parse_number(match["rate"]) if match else None
    return Rate(rate) if rate is not None and rate <= WHOLE else None


def parse_date(text: str) -> date | None:
    """Understands a date such as "2027.03.09."."""
    return make_date(re.fullmatch(DATE, text))


def parse_document_number(text: str) -> str | None:
    """Understands the number of a document: one word with a digit, which is no date."""
    is_date = re.fullmatch(ANY_DATE, text) is not None
    return text if re.fullmatch(DOCUMENT_NUMBER, text) and not is_date else None


def _list_decimals(symbol: str) -> Sequence[int]:
    currency = find_currency(symbol)
    if currency:
        return list_possible_decimals(currency)
    # A word such as "Paid" is no currency.
    return () if CURRENCY.fullmatch(symbol) is None else USUAL_DECIMALS
