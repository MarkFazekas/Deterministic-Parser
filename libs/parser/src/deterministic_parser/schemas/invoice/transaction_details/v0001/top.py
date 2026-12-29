"""Reads the two titles and the gross amount."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details.v0001 import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.amounts import find_currency
from deterministic_parser.schemas.invoice.transaction_details.v0001.frame import TITLE_SIZE
from deterministic_parser.schemas.invoice.transaction_details.v0001.grid import GROSS_FORM, are_at_place
from deterministic_parser.schemas.invoice.transaction_details.v0001.texts import has_label, squash

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.transaction_details.v0001.amounts import Currency
    from deterministic_parser.schemas.invoice.transaction_details.v0001.grid import Field
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Parts, Sheet

# The titles of a payment that was sent. Another one, such as that of a refund, can turn the meaning of the page around.
WITH_NAME = re.compile(r"(?:Payment sent to|Invoice from(?: to)?)\s(?P<name>(?:.|\s)+)")
WITHOUT_NAME = re.compile("(?:Payment|Invoice|Recurring) Sent|Invoice")
# All lengths are in points at the usual scale.
TITLE_LINE = 18
TITLE_DISTANCE = (14, 25)
TITLE_TO_FIELDS = (22, 39)


class Paid(NamedTuple):
    """The gross amount and its currency."""

    amount: Decimal
    currency: Currency


def read_names(document: Document, parts: Parts, receiver: str) -> list[str]:
    """Reads the two titles, and returns the names of the seller that the page prints. They must be the same."""
    seller = _read_title(document, parts, receiver)
    names = list(filter(None, (seller, receiver)))
    if len(set(map(squash, names))) > 1:
        document.warn("names_differ", "The name in the title is not that of the receiver.")
    return names


def read_gross(sheet: Sheet, fields: Sequence[Field]) -> Paid | None:
    """Reads the gross amount, which says what the currency is. Money that came in is another kind of page."""
    gross = next(field for field in fields if field.label == labels.GROSS)
    is_at_place = are_at_place(sheet.frame, gross, GROSS_FORM)
    if len(gross.lines) != 1 or not is_at_place:
        return None
    currency = find_currency(gross.text)
    amount = currency.parse_paid(gross.text) if currency else None
    if currency is None or amount is None:
        return None
    sheet.document.label(gross.wording, labels.GROSS)
    sheet.document.data.read("gross_amount", *gross.lines, convert=currency.parse_paid)
    sheet.document.data.derive("currency", currency.code)
    return Paid(amount, currency)


def _read_title(document: Document, parts: Parts, receiver: str) -> str:
    """Reads the two titles, and returns the name of the seller if the second one has it."""
    document.label(parts.page_title, labels.PAGE_TITLE)
    title = "\n".join(line.text for line in parts.title)
    with_name = WITH_NAME.fullmatch(title)
    is_known = with_name or WITHOUT_NAME.fullmatch(title)
    is_clear = not any(map(has_label, parts.title))
    if not is_known or not is_clear or not _is_at_place(parts):
        return ""
    name = with_name["name"] if with_name else ""
    if labels.tells_of_return(_leave_out_name(name, receiver)):
        return ""
    document.data.read("title", *parts.title)
    return name


def _leave_out_name(text: str, receiver: str) -> str:
    """Returns what stands behind the name of the receiver, which can have other line breaks, or all of the text."""
    letters = map(re.escape, squash(receiver))
    name = re.match(r"\s*".join(letters), text)
    return text[name.end() :] if name else text


def _is_at_place(parts: Parts) -> bool:
    """Tells whether the title fills the space between the title of the page and the fields."""
    frame, title = parts.frame, parts.title
    if not frame.are_texts(title, TITLE_SIZE, frame.left):
        return False
    is_full = blocks.are_full(frame, title, frame.width)
    first, last = title[0], title[-1]
    is_near = frame.follows(parts.page_title, first, TITLE_DISTANCE)
    is_closed = frame.precedes(last, parts.fields[0], TITLE_TO_FIELDS)
    return is_full and is_near and is_closed and frame.are_connected(title, TITLE_LINE)
