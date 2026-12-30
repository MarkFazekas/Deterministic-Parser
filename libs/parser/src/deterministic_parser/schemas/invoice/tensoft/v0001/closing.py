"""Reads the note below the totals, and warns about what is missing."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import find_currency
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import STATUS
from deterministic_parser.schemas.money import NUMBER, SYMBOL

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schemas.invoice.tensoft.v0001.boxes import Boxes
    from deterministic_parser.schemas.invoice.tensoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import Entry
    from deterministic_parser.schemas.invoice.tensoft.v0001.table import Body, Closing

SOME_MONEY = re.compile(rf"(?P<before>{SYMBOL})?\s?{NUMBER}\s?(?P<after>{SYMBOL})?")
# The words for the values below the labels of the dates in a message, in the order of the layout.
TERM_WORDS = (
    "payment method",
    "supply date",
    "due date",
    "invoice date",
    "accounting supply date",
    "invoice number",
)


def read_note(claims: Claims, closing: Closing) -> None:
    """Reads the note, which the issuer writes."""
    if not claims.read_note("note", closing.note):
        return
    STATUS.warn_about_sentences(claims.document, closing.note)
    printed = closing.payable.amount.text.rsplit(" ", 1)
    currency = find_currency(printed[-1])
    for line in closing.note:
        others = set(_list_currencies(line.text)) - {currency}
        if others:
            message = f'"{line.text}" has an amount in another currency than the amount payable.'
            claims.document.warn("other_currency", message, line)


def warn_about_missing(claims: Claims, boxes: Boxes, terms: Sequence[Entry], body: Body) -> None:
    """Warns once about all values that every original has and this document does not."""
    entries = (entry.lines for entry in terms)
    parts = {
        "name of the seller": boxes.seller.names,
        "name of the buyer": boxes.buyer.names,
        **dict(zip(TERM_WORDS, entries, strict=True)),
        "items": body.rows,
    }
    missing = [name for name, lines in parts.items() if not lines]
    if missing:
        last = missing.pop()
        listed = f"{', '.join(missing)} and {last}" if missing else last
        message = f"The document has no {listed}, although the layout always has them."
        claims.document.warn("part_missing", message)


def _list_currencies(text: str) -> Iterator[str]:
    for match in SOME_MONEY.finditer(text):
        for symbol in match.group("before", "after"):
            currency = find_currency(symbol) if symbol else None
            if currency:
                yield currency
