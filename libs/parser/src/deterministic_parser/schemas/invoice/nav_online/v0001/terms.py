"""Reads the two rows between the parties and the table: the payment with the dates, and the currency."""

import re
from datetime import date
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES
from deterministic_parser.schemas.invoice.nav_online.v0001.claims import split_field
from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    FIELD,
    FIELD_RIGHT,
    follows,
    is_left,
    is_right,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import (
    CURRENCY,
    DUE_DATE,
    ISSUE_DATE,
    PAYMENT,
    PERIOD,
    SETTLEMENT,
    STATUS,
    SUPPLY_DATE,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.values import parse_date, parse_period

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims, Field
    from deterministic_parser.schemas.invoice.nav_online.v0001.frame import Step

BETWEEN_ROWS = (21.5, 22.7)
TO_TABLE = (23, 24.3)
# In the order in which the layout prints them.
FIELDS = (
    (PAYMENT, "payment_method"),
    (SUPPLY_DATE, "supply_date"),
    (ISSUE_DATE, "issue_date"),
    (DUE_DATE, "due_date"),
)
BY_ORDER = (
    "The labels of the dates are not known, so only their order tells the supply, the issue and the due date apart."
)


class Terms(NamedTuple):
    """The labelled parts of both rows, and the text without a label at the end of the second one."""

    # The first line of them.
    start: Text
    fields: Sequence[Field]
    currency: Field | None
    period: Field | None
    note: Text | None

    @property
    def currency_code(self) -> str | None:
        """The code of the currency, if it is one."""
        printed = self.currency.rest.text if self.currency else ""
        return printed if printed in CODES else None

    def list_labels(self) -> Iterator[Text]:
        """Lists the labels, and the note, which has the same wording in every document of a language."""
        for field in (*self.fields, self.currency, self.period):
            if field:
                yield field.label
        if self.note:
            yield self.note


def find_terms(lines: Sequence[Text], table: Text) -> Terms | None:
    """Finds the rows directly above the table. The first one is missing if it is empty."""
    *others, second = lines or (table,)
    if not _is_row(second, table, TO_TABLE):
        return None
    fields: list[Field] = []
    start = second
    for first in others[-1:]:
        if _is_row(first, second, BETWEEN_ROWS):
            start = first
            fields = [field for field in map(split_field, first.cells) if field]
    currency, *cells = second.cells
    note = None
    if cells and is_right(cells[-1], FIELD_RIGHT):
        note = cells.pop()
    period = split_field(cells[0]) if cells else None
    return Terms(start, fields, split_field(currency), period, note)


def read_terms(claims: Claims, terms: Terms) -> None:
    """Reads both rows. What does not have the form of its value stays a leftover."""
    names = _name_by_place(terms.fields) if claims.is_foreign else _name_by_label(terms.fields)
    dates: dict[Label, date] = {}
    for field, label, name in names:
        convert = _parse_words if label is PAYMENT else parse_date
        found = convert(field.rest.text)
        if found and claims.label(field.label, label):
            claims.document.data.read(name, field.rest, convert=convert)
            _warn_about_state(claims, field.rest, label)
        if isinstance(found, date):
            dates[label] = found
    _check_dates(claims, dates)
    _read_currency(claims, terms)
    _read_period(claims, terms)


def _warn_about_state(claims: Claims, printed: Text, label: Label) -> None:
    if label is PAYMENT:
        STATUS.warn_about_method(claims.document, printed)


def _check_dates(claims: Claims, dates: Mapping[Label, date]) -> None:
    """Warns if the dates could be other ones than they seem.

    That is so in an unknown language, and if the last two of them are in an unusual order.
    """
    if claims.is_foreign and dates:
        claims.document.warn("dates_by_order", BY_ORDER)
    issued, due = dates.get(ISSUE_DATE), dates.get(DUE_DATE)
    if issued and due and due < issued:
        message = f"The due date {due} is before the issue date {issued}."
        claims.document.warn("dates_doubtful", message)


def _read_currency(claims: Claims, terms: Terms) -> None:
    if terms.currency is None or terms.currency_code is None:
        return
    if claims.label(terms.currency.label, CURRENCY):
        claims.document.data.read("currency", terms.currency.rest)


def _is_row(line: Text, below: Text, step: Step) -> bool:
    """Tells whether a line starts at the edge of the rows and is as far as usual from what is below it."""
    first = line.cells[0]
    return is_left(first, FIELD) and follows(line, below, step)


def _name_by_label(fields: Sequence[Field]) -> Iterator[tuple[Field, Label, str]]:
    """Finds out by their labels what the fields are. They have to be in the order of the layout."""
    names = list(FIELDS)
    for field in fields:
        while names:
            label, name = names.pop(0)
            if label.is_known(field.label.text):
                yield field, label, name
                break


def _name_by_place(fields: Sequence[Field]) -> Iterator[tuple[Field, Label, str]]:
    """Finds out by their order what the fields are, if all are there. Otherwise, a date could be any of them."""
    # The last one stands at the right edge.
    is_whole = len(fields) == len(FIELDS)
    if is_whole and is_right(fields[-1].rest, FIELD_RIGHT):
        for field, names in zip(fields, FIELDS, strict=True):
            yield field, *names


def _read_period(claims: Claims, terms: Terms) -> None:
    """Reads the period, and the note beside it, which is never there without a period."""
    if terms.period is None or (claims.is_foreign and terms.note is None):
        # Only both together tell in an unknown language what they are.
        return
    printed = terms.period.rest
    period = parse_period(printed.text)
    if period is None or not claims.label(terms.period.label, PERIOD):
        return
    claims.document.data.read("supply_start", printed, convert=lambda _: period.start)
    claims.document.data.derive("supply_end", period.end)
    # Another note could change what is to be paid, so it must be known, or be returned for an unknown language.
    if terms.note and _is_note(claims, terms.note):
        claims.document.data.read("period_note", terms.note)
        STATUS.warn_about_sentences(claims.document, [terms.note])


def _is_note(claims: Claims, note: Text) -> bool:
    if claims.is_foreign:
        return note.search("[0-9:]") is None
    return SETTLEMENT.is_known(note.text)


def _parse_words(text: str) -> str | None:
    """Accepts a payment method, which is never a number and has no second label."""
    return None if re.search("[0-9:]", text) else text
