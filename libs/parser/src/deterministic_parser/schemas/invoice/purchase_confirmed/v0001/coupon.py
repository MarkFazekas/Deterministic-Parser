"""Reads the label of a coupon, such as `Coupon: WELCOME (17.5% off once)`, whose code and duration can be missing."""

import re
from itertools import compress, pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import parse_paid
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import COUPON, has_any_label
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.wrapping import is_one_word, is_wrapped, join_lines
from deterministic_parser.schemas.money import parse_percentage

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines

# In points at the usual scale. A line of the label wraps here.
LABEL_WIDTH = 146
HUNDRED = 100
# The parts of the terms, which start on a line of their own.
MARKS = (r"^\(", r"(?<=\s)off(?=\s|\)$)", r"\)$")
PROMISE = r"(?<=^\()[^()\n]+(?=\soff\b)"
DURATION = r"(?<=\soff\s)[^()]+(?=\)$)"
# Such as "once" and "for 3 months".
DURATION_FORM = re.compile(r"for [0-9]+ months?|[^\W\d_]\w*(?: [^\W\d_]\w*)*")


class Name(NamedTuple):
    """The label itself, and the lines of the code."""

    label: Text
    code: Sequence[Text]


class Terms(NamedTuple):
    """What stands in the parentheses."""

    marks: Sequence[Text]
    promise: Text
    duration: Text | None
    # What the promise says: a part of the price in percent, or an amount.
    rate: Decimal | None
    amount: Decimal | None


class PrintedCoupon(NamedTuple):
    """All parts of the label; nothing is claimed yet."""

    name: Name
    terms: Terms


def find_coupon(frame: Frame, page: Text, lines: Lines, currency: Currency) -> PrintedCoupon | None:
    """Finds the parts of the label, if all of them are certain."""
    openings = [line.text[0] == "(" for line in lines]
    starts = list(compress(range(len(lines)), openings))
    # The first line has the label.
    start = starts[0] if len(starts) == 1 else 0
    if start == 0:
        return None
    name = _find_name(frame, lines[:start])
    pairs = pairwise(lines[start:])
    are_wrapped = [is_wrapped(frame, *pair, LABEL_WIDTH) for pair in pairs]
    if name is None or not all(are_wrapped):
        return None
    terms = _find_terms(page.pick(lines[start:]), currency)
    return PrintedCoupon(name, terms) if terms else None


def read_coupon(document: Document, coupon: PrintedCoupon) -> None:
    """Reads the parts of the label."""
    name, terms = coupon
    document.label(name.label, COUPON)
    document.data.read("coupon_code", *name.code)
    for mark in terms.marks:
        document.fixed_text(mark, mark.text)
    if terms.rate is None:
        document.data.read("coupon_amount", terms.promise, convert=lambda _: terms.amount)
    else:
        document.data.read("coupon_rate", terms.promise, convert=parse_percentage)
    document.data.read("coupon_duration", terms.duration)


def _find_name(frame: Frame, lines: Lines) -> Name | None:
    """Finds the label and the code, which is missing if the label has no colon."""
    first, *others = lines
    label = first.find_words(COUPON)
    if label is None or label.left != first.left:
        return None
    beside = first.leave_out(label)
    code = [beside, *others] if beside else others
    has_colon = label.text.endswith(":")
    if bool(code) != has_colon or any(map(has_any_label, code)):
        return None
    has_space = any(" " in line.text for line in code)
    is_certain = not has_space and is_one_word(frame, lines, LABEL_WIDTH, label)
    return Name(label, code) if is_certain else None


def _find_terms(text: Text, currency: Currency) -> Terms | None:
    marks = list(filter(None, map(text.search, MARKS)))
    promise = text.search(PROMISE)
    duration = text.search(DURATION)
    if len(marks) != len(MARKS) or promise is None:
        return None
    if duration and not _is_duration(duration.lines):
        return None
    rate = _parse_rate(promise.text)
    paid = parse_paid(promise.text)
    amount = paid.amount if paid and paid.currency == currency else None
    is_understood = rate is not None or amount is not None
    return Terms(marks, promise, duration, rate, amount) if is_understood else None


def _is_duration(lines: Lines) -> bool:
    is_known = DURATION_FORM.fullmatch(join_lines(lines)) is not None
    return is_known and not any(map(has_any_label, lines))


def _parse_rate(text: str) -> Decimal | None:
    rate = parse_percentage(text)
    return rate if rate is not None and 0 <= rate <= HUNDRED else None
