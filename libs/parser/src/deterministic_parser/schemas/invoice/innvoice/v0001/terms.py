"""Reads the row between the boxes and the table: the payment method and three dates."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.innvoice.v0001.labels import LABELS, STATUS, TERMS
from deterministic_parser.schemas.invoice.innvoice.v0001.values import parse_date

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import Top

# In the order in which the layout prints them.
DATES = ("issue_date", "supply_date", "due_date")


def read_terms(claims: Claims, top: Top) -> None:
    """Reads each label with the value below it.

    Each date belongs to the label at its own left edge. A proforma has neither at the third place, which stays empty,
    so a date without a label is a leftover and never moves to another one.
    """
    names = ("payment_method", *DATES)
    printed = dict(zip(names, top.terms, strict=False))
    for name, label_text, label in zip(names, top.term_labels, TERMS, strict=True):
        if not label_text or not claims.label(label_text, label):
            continue
        if name in DATES:
            claims.document.data.read(name, printed.get(name), convert=parse_date)
        else:
            _read_method(claims, printed.get(name))


def _read_method(claims: Claims, method: Text | None) -> None:
    if method and claims.document.data.read("payment_method", method, convert=_parse_words):
        STATUS.warn_about_method(claims.document, method)


def _parse_words(text: str) -> str | None:
    """Accepts a payment method, which is never a number and has no second label."""
    is_label = any(label.resembles(text) for label in LABELS)
    return None if is_label or re.search("[0-9:]", text) else text
