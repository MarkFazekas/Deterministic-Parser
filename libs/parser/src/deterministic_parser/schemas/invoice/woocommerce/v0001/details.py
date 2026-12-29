"""Reads the numbers, the dates and the payment method beside the buyer."""

import re
from functools import partial
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.woocommerce.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.woocommerce.v0001.labels import (
    INVOICE_DATE,
    INVOICE_LABELS,
    INVOICE_NUMBER,
    ORDER_DATE,
    ORDER_LABELS,
    ORDER_NUMBER,
    PAYMENT_METHOD,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.woocommerce.v0001.language import Language
    from deterministic_parser.schemas.invoice.woocommerce.v0001.top import Detail

    Details = Sequence[Detail]
    Convert = Callable[[str], str | date | None]
    HadNoSpace = Callable[[Text, Text, float], bool]

FIELDS: Mapping[Label, str] = MappingProxyType(
    {
        INVOICE_NUMBER: "invoice_number",
        INVOICE_DATE: "issue_date",
        ORDER_NUMBER: "order_number",
        ORDER_DATE: "order_date",
        PAYMENT_METHOD: "payment_method",
    }
)
ALL_LABELS = (*INVOICE_LABELS, *ORDER_LABELS)
VALUE_WIDTH = 96
# It has a digit and no space, and is not a date.
NUMBER = re.compile(r"(?=.*[0-9])(?![0-9]+([./-])[0-9]+\1[0-9]+$)#?[A-Za-z0-9]+(?:[./_-][A-Za-z0-9]+)*")
# A digit or a colon would be a part of another text.
METHOD = re.compile(r"[^\W\d_](?:[^\d:]*[^\s\d:])?")


def read_details(document: Document, frame: Frame, details: Details, language: Language) -> None:
    """Reads all rows, or none if their labels are not certain."""
    labels = _find_known(details)
    if len(labels) != len(details) or not _is_in_order(labels):
        labels = _find_by_place(details, language)
    printed = [detail.lines[0].text for detail in details]
    reader = _Reader(document, frame, printed)
    for detail, label in zip(details, labels, strict=False):
        if reader.read(label, detail.lines):
            document.label_by_place(detail.label, label)


def _find_known(details: Details) -> list[Label]:
    wordings = [detail.label.text for detail in details]
    return [label for wording in wordings for label in ALL_LABELS if label.is_known(wording)]


def _is_in_order(labels: Sequence[Label]) -> bool:
    """Tells whether the labels are in the order of the layout, and none is there twice."""
    places = [ALL_LABELS.index(label) for label in labels]
    return places == sorted(set(places))


def _find_by_place(details: Details, language: Language) -> list[Label]:
    """Finds what unknown labels mean by their order, which says it only if all three of the order are there."""
    if language.invoice:
        return list(ALL_LABELS) if len(details) == len(ALL_LABELS) else []
    known = _find_known(details)
    # They are those of the invoice, because the language would be known if one of the order were.
    are_first = known == _find_known(details[: len(known)])
    has_all = len(details) == len(known) + len(ORDER_LABELS)
    is_clear = language.template and known and has_all
    if is_clear and are_first and _is_in_order(known):
        return [*known, *ORDER_LABELS]
    return []


class _Reader:
    """Reads the values."""

    def __init__(self, document: Document, frame: Frame, printed: Sequence[str]) -> None:
        self._document = document
        self._frame = frame
        self._printed = printed

    def read(self, label: Label, lines: Lines) -> bool:
        """Reads a value in the only form that it can have, and tells whether it is read."""
        if label == PAYMENT_METHOD:
            return self._read_method(lines)
        if label in {INVOICE_DATE, ORDER_DATE}:
            return self._read(label, lines, self._parse_date)
        # A number is broken only where its line ends.
        is_long = self._are_full(lines, self._frame.is_broken)
        return is_long and self._read(label, lines, _parse_number)

    def _read_method(self, lines: Lines) -> bool:
        is_wrapped = self._are_full(lines, self._frame.is_wrapped)
        if not is_wrapped or any(map(self._has_label, lines)):
            return False
        return self._read(PAYMENT_METHOD, lines, _parse_method)

    def _has_label(self, line: Text) -> bool:
        find = partial(line.find_words, any_case=True)
        return any(map(find, self._document.labels))

    def _are_full(self, lines: Lines, had_no_space: HadNoSpace) -> bool:
        """Tells whether each line but the last one had no space for more."""
        are_full = [had_no_space(*pair, VALUE_WIDTH) for pair in pairwise(lines)]
        return all(are_full)

    def _read(self, label: Label, lines: Lines, convert: Convert) -> bool:
        fields = self._document.data
        stored = fields.read(FIELDS[label], *lines, convert=convert)
        return stored is not None

    def _parse_date(self, text: str) -> date | None:
        return parse_date(text, self._printed)


def _parse_number(text: str) -> str | None:
    return text if NUMBER.fullmatch(text.replace("\n", "")) else None


def _parse_method(text: str) -> str | None:
    return text if METHOD.fullmatch(text) else None
