"""Understands the values of the layout. What does not have exactly their form is nothing."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES, list_possible_decimals
from deterministic_parser.schemas.dates import make_date
from deterministic_parser.schemas.invoice.linkedin.v0001.labels import LABELS
from deterministic_parser.schemas.sums import ZERO, Sums, compare, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence
    from datetime import date

    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch

    Amounts = Mapping[str, Decimal]

# Thousands are always separated.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
AMOUNT = re.compile(f"(?P<code>[A-Z]{{3}})(?P<number>{NUMBER})")
PERCENTAGE = re.compile(f"(?P<number>{NUMBER})%")
# The month comes first, as the later days of a month show, and nothing has a leading zero.
DATE = re.compile("(?P<month>[1-9][0-9]?)/(?P<day>[1-9][0-9]?)/(?P<year>[0-9]{4})")
CODE = re.compile("(?=.*[0-9])[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
DATE_WITH_HYPHENS = re.compile("[0-9]{1,4}-[0-9]{1,2}-[0-9]{1,4}")
# The last part of a domain has only letters, or is one with other letters in its technical form.
EMAIL = re.compile(r"[^\s@:;,]+@[^\s@:;,]+[.](?:[^\W\d_]{2,}|xn--[A-Za-z0-9-]+)")
FREQUENCY = re.compile("[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
# The kind of a card with its last digits, or one word.
PAYMENT_METHOD = re.compile(r"[^\s*:]+(?:\s[^\s*:]+)*\s[*]{4}[0-9]{4}|[^ *:]+")

LETTER = r"[^\W\d_]"
# What happened to a payment, as in "Refund to VISA ****0000". It turns the meaning of the invoice around.
RETURNED = (
    r"refund|revers|return|charge\s?-?back|dispute|cancel|denied|decline|fail|pending|unpaid|\bpaid\b|\bvoid|expired"
)
# A label of the layout, which is not in its column then.
KNOWN_WORDINGS = (wording.rstrip(":") for label in LABELS for wording in label.wordings)
LABEL_WORDINGS = "|".join(map(re.escape, KNOWN_WORDINGS))
LABEL_AT_START = rf"^(?:{LABEL_WORDINGS})(?!\w)"
# An amount, a date such as "4-May-2031", and an address.
OTHER_VALUE = rf"^[A-Z]{{3}}[0-9]+$|[0-9][.,][0-9]|\b[0-9]+[-./]{LETTER}+[-./][0-9]+\b|@"
NO_WORDING = re.compile(f"(?i:{RETURNED}|{LABEL_AT_START})|{OTHER_VALUE}")


class Currency(NamedTuple):
    """The currency of the invoice, and the number of decimals of its amounts."""

    code: str
    decimals: int

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount such as `EUR1,249.90`."""
        rate = self.parse_rate(text)
        if rate is None or count_decimals(rate) > self.decimals:
            return None
        return rate

    def parse_rate(self, text: str) -> Decimal | None:
        """Understands the price of one piece, which can have more decimals."""
        match = AMOUNT.fullmatch(text)
        if match is None or match["code"] != self.code:
            return None
        rate = parse_number(match["number"])
        if rate is None or count_decimals(rate) < self.decimals:
            return None
        return rate

    def parse_discount(self, text: str) -> Decimal | None:
        """Understands an amount that is taken off, such as `-EUR12.80`."""
        number = text.removeprefix("-")
        amount = None if number == text else self.parse(number)
        return None if amount is None else -amount


def find_currency(amount: str) -> Currency | None:
    """Finds the currency by the code before an amount, if the amount has as many decimals as it can have."""
    match = AMOUNT.fullmatch(amount)
    if match is None or match["code"] not in CODES:
        return None
    _, _, fraction = match["number"].partition(".")
    decimals = len(fraction)
    code = match["code"]
    return Currency(code, decimals) if decimals in list_possible_decimals(code) else None


def parse_number(text: str) -> Decimal | None:
    """Understands a number that is not negative."""
    if re.fullmatch(NUMBER, text) is None:
        return None
    return Decimal(text.replace(",", ""))


def parse_percentage(text: str) -> Decimal | None:
    """Understands a percentage such as `8.25%`."""
    match = PERCENTAGE.fullmatch(text)
    return parse_number(match["number"]) if match else None


def parse_date(text: str) -> date | None:
    """Understands a date such as `10/23/2027`."""
    return make_date(DATE.fullmatch(text))


def parse_code(text: str) -> str | None:
    """Understands a number of an invoice, a transaction or a tax payer. It has a digit and is no date."""
    is_code = CODE.fullmatch(text) and not DATE_WITH_HYPHENS.fullmatch(text)
    return text if is_code else None


def parse_email(text: str) -> str | None:
    """Understands an email address."""
    return text if EMAIL.fullmatch(text) else None


def parse_frequency(text: str) -> str | None:
    """Understands how often is paid. It is one word, so a word such as "canceled" behind it is noticed."""
    return text if FREQUENCY.fullmatch(text) and _is_wording(text) else None


def parse_payment_method(text: str) -> str | None:
    """Understands a payment method such as `VISA ****0000`."""
    return text if PAYMENT_METHOD.fullmatch(text) and _is_wording(text) else None


def _is_wording(text: str) -> bool:
    """Tells whether a free word has letters, and is no label or value of another field and no change of a payment."""
    has_letter = re.search(LETTER, text) is not None
    return has_letter and NO_WORDING.search(text) is None


def find_mistakes(items: Sequence[ItemAmounts], amounts: Amounts, decimals: int) -> Iterator[Mismatch]:
    """Describes what does not add up. The discount is one of the items, because the subtotal is printed below it."""
    total = amounts.get("total", ZERO)
    sums = Sums(items, total, decimals)
    yield from sums.find_item_mistakes()
    yield from sums.find_mistakes(amounts)
    left = total - amounts.get("amount_paid", ZERO)
    balance = amounts.get("balance", ZERO)
    yield from compare(("The total without the payment is", left), ("the balance is", balance), decimals)
