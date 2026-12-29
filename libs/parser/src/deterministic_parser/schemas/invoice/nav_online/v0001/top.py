"""Reads the title, which tells the kind of the document, and the numbers below it."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Field, split_field
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import (
    CREDIT_NOTE,
    INVOICE,
    INVOICE_NUMBER,
    LABELS,
    ORIGINAL_NUMBER,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.values import parse_code
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims

CREDIT = "credit note"
CONTRADICTION = "contradictory_kind"
KINDS = ((INVOICE, "invoice"), (CREDIT_NOTE, CREDIT))
OTHER_LABELS = tuple(label for label in LABELS if label not in {INVOICE, CREDIT_NOTE})


class Top(NamedTuple):
    """The title and the numbers. Without a clear title, nobody can tell what the lines are."""

    title: Text | None = None
    number: Field | None = None
    original_number: Field | None = None

    def list_labels(self) -> Iterator[Text]:
        """Lists the title and the labels."""
        if self.title:
            yield self.title
        for field in (self.number, self.original_number):
            if field:
                yield field.label


def find_top(lines: Sequence[Text]) -> Top:
    """Finds the parts by their order: the number of the document is always the last line."""
    fields = [split_field(line) for line in lines[1:]]
    if None in fields or not lines or lines[0].search("[0-9:]"):
        return Top()
    match fields:
        case []:
            return Top(lines[0])
        case [number]:
            return Top(lines[0], number)
        case [original_number, number]:
            return Top(lines[0], number, original_number)
    return Top()


def read_top(claims: Claims, top: Top) -> str | None:
    """Reads the parts, and returns the kind of the document if the title is a known one."""
    if top.title is None:
        return None
    _read_number(claims, top.number, INVOICE_NUMBER, "invoice_number")
    return _read_title(claims.document, top.title)


def read_original_number(claims: Claims, top: Top, total: Decimal | None) -> None:
    """Reads the number of the invoice that this document cancels.

    In an unknown language, the label could say something else, such as that the invoice is changed. Only a negative
    total proves that it is cancelled.
    """
    is_negative = total is not None and total < 0
    if is_negative or not claims.is_foreign:
        _read_number(claims, top.original_number, ORIGINAL_NUMBER, "other_document_number")


def check_kind(document: Document, top: Top, kind: str, total: Decimal) -> None:
    """Warns if the rest of the document contradicts a known title. The rest alone never tells the kind."""
    start = f'The title says that this is of the kind "{kind}", but'
    is_credit = kind == CREDIT
    is_negative = total < 0
    if total and is_credit != is_negative:
        document.warn(CONTRADICTION, f"{start} the total is {total}.", top.title)
    has_original = top.original_number is not None
    if is_credit != has_original:
        found = "the number" if has_original else "no number"
        document.warn(CONTRADICTION, f"{start} it has {found} of an original invoice.", top.title)


def _read_number(claims: Claims, field: Field | None, label: Label, name: str) -> None:
    if field is None or parse_code(field.rest.text) is None:
        return
    if claims.label(field.label, label):
        claims.document.data.read(name, field.rest)
        warn_about_form(claims.document, field.rest, "an invoice number")


def _read_title(document: Document, title: Text) -> str | None:
    """Reads the title as it is printed, unless it is a label of the layout that belongs to another place."""
    if any(label.resembles(title.text) for label in OTHER_LABELS):
        return None
    document.data.read("title", title)
    for label, kind in KINDS:
        if label.is_known(title.text):
            document.data.derive("kind", kind)
            return kind
    message = f'"{title.text}" is not a known title, so `kind` is empty; it may be an invoice or a credit note.'
    document.warn("unknown_kind", message, title)
    return None
