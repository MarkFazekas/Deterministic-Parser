"""Reads the discount below the items: its label with the code, sometimes its rate, and its amount."""

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.digistore24.v0001.amounts import parse_money, parse_percentage
from deterministic_parser.schemas.invoice.digistore24.v0001.sums import Discount
from deterministic_parser.schemas.invoice.digistore24.v0001.table import QUANTITY, TOTAL_PRICE

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.table import Row

DISCOUNT = Label("discount", "Discount", "Discount code")
# The code stands in quotation marks behind the label.
CODE_LABEL = r'^[^"]+(?=\s")'
CODE = r'(?<=")[\s\S]+(?="$)'
MARKS = ('"', '"$')


def read_discount(document: Document, rows: Sequence[Row], currency: str) -> Discount:
    """Reads the discount, if there is one. Nothing is read without its known label."""
    if not rows:
        return Discount()
    first = rows[0]
    page = document.pages[first.description.page - 1]
    label = page.pick(row.description for row in rows)
    if not _read_label(document, label):
        return Discount()
    percentage = first.numbers.get(QUANTITY)
    rate = document.data.read("discount_rate", percentage, convert=parse_percentage)
    convert = partial(_convert, currency=currency)
    amount = document.data.read("discount", first.numbers[TOTAL_PRICE], convert=convert)
    return Discount(amount or Decimal(0), rate)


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
