"""Reads the discount below the items: its label with the code, sometimes its rate, and its amount."""

from functools import partial
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import count_usual_decimals
from deterministic_parser.schemas.invoice.digistore24.v0001.amounts import (
    parse_money,
    parse_percentage,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.labels import DISCOUNT
from deterministic_parser.schemas.invoice.digistore24.v0001.table import QUANTITY, TOTAL_PRICE
from deterministic_parser.schemas.sums import HALF, PERCENT, ZERO, count_decimals, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.table import Row
    from deterministic_parser.schemas.sums import ItemAmounts

# The code stands in quotation marks behind the label.
CODE_LABEL = r'^[^"]+(?=\s")'
CODE = r'(?<=")[\s\S]+(?="$)'
MARKS = ('"', '"$')


def read_discount(document: Document, rows: Sequence[Row], items: Sequence[ItemAmounts], currency: str) -> Decimal:
    """Reads the discount, which is zero if there is none. Nothing is read without its known label."""
    if not rows:
        return ZERO
    first = rows[0]
    page = document.pages[first.description.page - 1]
    label = page.pick(row.description for row in rows)
    if not _read_label(document, label):
        return ZERO
    convert = partial(_convert, currency=currency)
    amount = document.data.read("discount", first.numbers[TOTAL_PRICE], convert=convert)
    percentage = first.numbers.get(QUANTITY)
    rate = document.data.read("discount_rate", percentage, convert=parse_percentage)
    decimals = count_usual_decimals(currency)
    if rate and amount and not _has_rate(items, amount, rate, decimals):
        item_sum = sum((item.printed for item in items), ZERO)
        exact = ("The discount rate of the items gives", item_sum * rate * PERCENT)
        document.warn(*describe_mismatch(exact, ("the discount is", amount), decimals))
    return amount or ZERO


def _has_rate(items: Sequence[ItemAmounts], amount: Decimal, rate: Decimal, decimals: int) -> bool:
    """Tells whether the discount fits its rate, which may be rounded itself."""
    smallest = HALF.scaleb(-decimals)
    half_step = HALF.scaleb(-count_decimals(rate))
    printed = sum((item.printed for item in items), ZERO)
    exact = sum((item.exact for item in items), ZERO)
    for each in (printed, exact):
        difference = abs(amount - each * rate * PERCENT)
        if difference <= smallest + abs(each) * half_step * PERCENT:
            return True
    return False


def _read_label(document: Document, text: Text) -> bool:
    label = text.search(CODE_LABEL)
    if label is None:
        return document.label(text, DISCOUNT)
    code = text.search(CODE)
    if code is None or not document.label(label, DISCOUNT):
        return False
    document.data.read("discount_code", code)
    for pattern in MARKS:
        mark = text.search(pattern)
        if mark:
            document.fixed_text(mark, '"')
    return True


def _convert(text: str, currency: str) -> Decimal | None:
    """Understands an amount in the currency of the document."""
    money = parse_money(text)
    return money.amount if money and money.currency == currency else None
