"""Reads the details of the order, each of which has a label before it."""

import re
from itertools import product
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.dates import MONTHS, make_date
from deterministic_parser.schemas.invoice.rounded_table.v0001 import labels
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import are_wrapped
from deterministic_parser.schemas.invoice.rounded_table.v0001.wordings import parse_words

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import Lines

    type Convert = Callable[[str], str | date | None]

WIDTH = 190.4
NAMES = "|".join(MONTHS)
DATE = re.compile(f"(?P<month>{NAMES}) (?P<day>[1-9]|[12][0-9]|3[01]) (?P<year>[0-9]{{4}})")
# It has no space, and is not a date.
CODE = re.compile(r"(?![0-9]+([./-])[0-9]+\1[0-9]+$)\w+(?:[./#-]+\w+)*")
DIGIT = re.compile("[0-9]")
COLON = r":(?:\s|$)"


def _parse_date(text: str) -> date | None:
    return make_date(DATE.fullmatch(text))


def _parse_number(text: str) -> str | None:
    """Understands a number, which has a digit."""
    return _parse_long_number(text) if DIGIT.search(text) else None


def _parse_long_number(text: str) -> str | None:
    """Understands a number that is too long for the rest of its line. No single word is as long as that."""
    return text if CODE.fullmatch(text.replace("\n", "")) else None


FIELDS: Mapping[Label, tuple[str, Convert]] = MappingProxyType(
    {
        labels.ORDER_NUMBER: ("order_number", _parse_number),
        labels.INVOICE_NUMBER: ("invoice_number", _parse_number),
        labels.INVOICE_DATE: ("issue_date", _parse_date),
        labels.ORDER_DATE: ("order_date", _parse_date),
        labels.PAYMENT_METHOD: ("payment_method", parse_words),
        labels.SHIPPING_METHOD: ("shipping_method", parse_words),
        labels.ORIGINAL_INVOICE: ("original_invoice_number", _parse_number),
    }
)


class _Detail(NamedTuple):
    """A label, the text behind it, and the lines below it."""

    label: Label
    wording: Text
    rest: Text | None
    first: Text
    others: list[Text]

    @property
    def is_clear(self) -> bool:
        """Tells whether the text goes on only because its line was full, and has no other label in it."""
        colons = [line.search(COLON) for line in self.others]
        if self.rest is None or any(colons):
            return False
        return are_wrapped((self.first, *self.others), WIDTH)

    @property
    def printed(self) -> str:
        """The text on one line."""
        parts = filter(None, (self.rest, *self.others))
        return "".join(part.text for part in parts)

    def read(self, document: Document) -> bool:
        """Reads the text into its field, if it is clear, and tells whether it did."""
        if not self.is_clear:
            return False
        name, convert = FIELDS[self.label]
        if convert is _parse_number and not self.rest:
            convert = _parse_long_number
        parts = (self.rest, *self.others)
        if not document.data.read(name, *parts, convert=convert):
            return False
        return document.label(self.wording, self.label)


def read_details(document: Document, lines: Lines, *, is_credit: bool) -> Mapping[Label, str]:
    """Reads the details that stand in their usual order, and returns their texts by their labels."""
    details = _find_details(document, lines)
    clear = [detail for detail in details if not _has_label(document, detail.others)]
    # Only a credit invoice belongs to another one.
    expected = [label for label in labels.DETAILS if is_credit or label is not labels.ORIGINAL_INVOICE]
    found = [detail.label for detail in details]
    if found != [label for label in expected if label in found]:
        return {}
    return {detail.label: detail.printed for detail in clear if detail.read(document)}


def _find_details(document: Document, lines: Lines) -> list[_Detail]:
    details: list[_Detail] = []
    for line in lines:
        found = document.split_label(line, *labels.DETAILS)
        if found:
            detail = _Detail(*found, first=line, others=[])
            details.append(detail)
        elif details:
            details[-1].others.append(line)
    return details


def _has_label(document: Document, lines: Lines) -> bool:
    """Tells whether there is a known label in the lines below a label. `split_label` looks for one behind it."""
    pairs = product(lines, document.labels)
    found = [line.find_words(label, any_case=True) for line, label in pairs]
    return any(found)
