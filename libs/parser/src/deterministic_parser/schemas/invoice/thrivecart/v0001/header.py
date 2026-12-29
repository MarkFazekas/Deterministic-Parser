"""Reads the texts above the table."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.thrivecart.v0001.amounts import find_currency
from deterministic_parser.schemas.invoice.thrivecart.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import INDENT, USUAL_SIZE
from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import (
    BILLING,
    COMPANY,
    HEADLINE,
    INVOICE,
    PAID,
)
from deterministic_parser.schemas.invoice.thrivecart.v0001.texts import read_block
from deterministic_parser.schemas.invoice.thrivecart.v0001.top import LINE, SMALL_SIZE

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.thrivecart.v0001.top import Top

LARGE_SIZE = 16.8
# The width of the right column.
WIDTH = 245.5
# From the top of one line to the top of the next.
HEADLINE_TO_AMOUNT = 13.2
AMOUNT_TO_PAID = 21.2
PAID_LINE = 9.75
# The number is filled up with zeros, and the payments that follow the first one count up behind a hyphen.
NUMBER = re.compile("[0-9]{9,}(?:-[0-9]+)?")
METHOD = re.compile(r"[^\W\d_]+(?:\s[^\W\d_]+)*")
HEADLINE_NAME = r"^Total"
CODE = r"(?<=\()[A-Z]{3}(?=\)$)"
MARKS = (r"\((?=[A-Z]{3}\)$)", r"\)$")


class Headline(NamedTuple):
    """The currency of the invoice, and the total at the top."""

    currency: Currency
    total: Decimal


def read_header(document: Document, frame: Frame, top: Top) -> Headline | None:
    """Reads all texts, and returns the total with its currency."""
    if top.date:
        document.data.read("issue_date", top.date, convert=parse_date)
    if document.label(top.company, COMPANY):
        read_block(document, "seller", top.seller)
    if top.billing and document.label(top.billing.label, BILLING):
        read_block(document, "buyer", top.billing.lines)
    if len(top.number) > 1:
        _read_long_number(document, frame, top.number)
    else:
        _read_number(document, frame, top.number[0])
    if top.paid and _is_paid(frame, top):
        _read_paid(document, top.paid)
    return _read_headline(document, frame, top)


def _read_number(document: Document, frame: Frame, line: Text) -> None:
    found = document.split_label(line, INVOICE)
    if found is None or not frame.is_text(line, USUAL_SIZE):
        return
    # Without a number, there is some space behind the label.
    indent = INDENT if line == found.wording else 0
    if frame.ends_at(line, indent) and document.label(found.wording, INVOICE):
        document.data.read("invoice_number", found.rest, convert=_parse_number)


def _read_long_number(document: Document, frame: Frame, lines: Lines) -> None:
    """Reads a number that moves below its label, and is broken only where its line ends."""
    label, *parts = lines
    if not frame.is_column(lines, USUAL_SIZE, LINE):
        return
    if not frame.is_wrapped(label, parts[0], WIDTH):
        return
    if frame.are_broken(parts, WIDTH) and document.label(label, INVOICE):
        document.data.read("invoice_number", *parts, convert=_parse_number)


def _parse_number(text: str) -> str | None:
    return text if NUMBER.fullmatch(text.replace("\n", "")) else None


def _is_paid(frame: Frame, top: Top) -> bool:
    """Tells whether the lines below the total are one text."""
    lines = top.paid
    if not frame.follows(top.amount, lines[0], AMOUNT_TO_PAID):
        return False
    if not frame.is_column(lines, SMALL_SIZE, PAID_LINE):
        return False
    are_wrapped = [frame.is_wrapped(*pair, WIDTH) for pair in pairwise(lines)]
    return all(are_wrapped)


def _read_paid(document: Document, lines: Lines) -> None:
    first, *others = lines
    found = document.split_label(first, PAID)
    if found is None:
        return
    if document.data.read("payment_method", found.rest, *others, convert=_parse_method):
        document.label(found.wording, PAID)


def _parse_method(text: str) -> str | None:
    return text if METHOD.fullmatch(text) else None


def _read_headline(document: Document, frame: Frame, top: Top) -> Headline | None:
    line, amount = top.headline, top.amount
    code = line.search(CODE)
    if code is None or not _is_headline(frame, line, amount):
        return None
    currency = find_currency(code.text, amount.text)
    total = currency.parse(amount.text) if currency else None
    if currency is None or total is None:
        return None
    document.label(line.search(HEADLINE_NAME), HEADLINE)
    document.data.read("currency", code)
    for mark in filter(None, map(line.search, MARKS)):
        document.fixed_text(mark, mark.text)
    document.data.read("headline_total", amount, convert=currency.parse)
    return Headline(currency, total)


def _is_headline(frame: Frame, line: Text, amount: Text) -> bool:
    are_texts = frame.is_text(line, USUAL_SIZE) and frame.is_text(amount, LARGE_SIZE)
    if not are_texts or not frame.are_right((line, amount)):
        return False
    return frame.follows(line, amount, HEADLINE_TO_AMOUNT)
