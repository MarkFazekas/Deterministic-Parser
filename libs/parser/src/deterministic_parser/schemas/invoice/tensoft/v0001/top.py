"""Reads the title, the row of the payment method, the dates and the number, and the last lines of each page."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.tensoft.v0001.labels import INVOICE, LABELS, STATUS, TERMS
from deterministic_parser.schemas.invoice.tensoft.v0001.values import METHOD, USUAL_NUMBER, parse_code, parse_date
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.tensoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import Entry, Sheet

METHOD_NAME = "payment_method"
NUMBER_NAME = "invoice_number"
# In the order in which the layout prints them.
NAMES = (METHOD_NAME, "supply_date", "due_date", "issue_date", "accounting_supply_date", NUMBER_NAME)


def read_title(document: Document, title: Text) -> None:
    """Reads the title as it is printed, and the kind of the document if the title is a known one."""
    others = (label for label in LABELS if label != INVOICE)
    is_label = any(label.resembles(title.text) for label in others)
    if is_label or title.search("[0-9:]"):
        return
    document.data.read("title", title)
    if INVOICE.is_known(title.text):
        document.data.derive("kind", "invoice")
        return
    message = f'"{title.text}" is not a known title, so `kind` is empty; it may be no invoice.'
    document.warn("unknown_kind", message, title)


def read_terms(claims: Claims, sheets: Sequence[Sheet]) -> None:
    """Reads each value with the label above it on the first page. The other pages have to repeat both."""
    fields = zip(TERMS, NAMES, strict=True)
    for column, (label, name) in enumerate(fields):
        entries = [sheet.terms[column] for sheet in sheets]
        _read_column(claims, entries, label, name)


def _read_column(claims: Claims, entries: Sequence[Entry], label: Label, name: str) -> None:
    first, *others = entries
    is_claimed = claims.label(first.label, label)
    if not is_claimed or not _read_entry(claims, name, first.lines):
        return
    repeated = [entry for entry in others if _is_same(first.lines, entry.lines)]
    for entry in repeated:
        if claims.label(entry.label, label):
            _repeat(claims.document, entry.lines)


def _is_same(first: Sequence[Text], other: Sequence[Text]) -> bool:
    printed = [line.text for line in first]
    return printed == [line.text for line in other]


def _read_entry(claims: Claims, name: str, lines: Sequence[Text]) -> bool:
    """Reads a value, and tells whether nothing is left of it."""
    if not lines:
        return True
    if name == METHOD_NAME:
        return _read_method(claims, lines)
    data = claims.document.data
    if name != NUMBER_NAME:
        date = data.read(name, *lines, convert=parse_date)
        return date is not None
    number = data.read(name, *lines, convert=parse_code)
    if number:
        warn_about_form(claims.document, lines[0], "the number of an invoice", USUAL_NUMBER, number)
    return number is not None


def _read_method(claims: Claims, lines: Sequence[Text]) -> bool:
    if claims.document.data.read(METHOD_NAME, *lines, convert=_parse_method) is None:
        return False
    STATUS.warn_about_method(claims.document, *lines)
    return True


def _parse_method(text: str) -> str | None:
    """Accepts a payment method, which has no second label and no other number than one between words."""
    is_label = any(label.resembles(text) for label in LABELS)
    return text if METHOD.fullmatch(text) and not is_label else None


def _repeat(document: Document, lines: Sequence[Text]) -> None:
    for line in lines:
        document.fixed_text(line, line.text)


def read_feet(document: Document, sheets: Sequence[Sheet]) -> None:
    """Returns the lines at the bottom, in which the program says something about itself. Each page repeats them."""
    foot = sheets[0].foot
    document.variable_text("program_note", *foot)
    STATUS.warn_about_sentences(document, foot)
    for sheet in sheets[1:]:
        if _is_same(sheet.foot, foot):
            _repeat(document, sheet.foot)
