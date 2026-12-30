"""Reads the row between the boxes and the table: the payment method, three dates and the number of the document."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billsoft.v0001.frame import find_middle, is_centered, is_text, split_cells
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import LABELS, STATUS, TERMS
from deterministic_parser.schemas.invoice.billsoft.v0001.values import parse_code, parse_date

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import Sheet

# In the order in which the layout prints them.
DATES = ("issue_date", "supply_date", "due_date")
BY_ORDER = (
    "The labels of the dates are not known, so only their order tells the issue, the supply and the due date apart."
)


def read_terms(claims: Claims, sheet: Sheet) -> None:
    """Reads each label with the value below it, which can be missing."""
    document = claims.document
    claimed = map(claims.label, sheet.terms, TERMS, strict=True)
    method, *are_dates, number = claimed
    cells = [_find_value(sheet, printed) for printed in sheet.terms]
    if method and cells[0]:
        _read_method(document, cells[0])
    if number:
        _read_number(document, cells[-1], sheet.foot.number)
    printed_dates = cells[1:-1] if all(are_dates) else ()
    dates = _read_dates(document, printed_dates)
    if claims.is_foreign and dates:
        document.warn("dates_by_order", BY_ORDER, sheet.page.page)
    _check_dates(document, dates)


def _read_method(document: Document, printed: Text) -> None:
    if document.data.read("payment_method", printed, convert=_parse_words):
        STATUS.warn_about_method(document, printed)


def _read_dates(document: Document, cells: Sequence[Text | None]) -> dict[str, date]:
    dates: dict[str, date] = {}
    # There are no cells if a label is not known.
    for name, cell in zip(DATES, cells, strict=False):
        found = document.data.read(name, cell, convert=parse_date)
        if found:
            dates[name] = found
    return dates


def _find_value(sheet: Sheet, label: Text) -> Text | None:
    """Finds the text in the middle below a label."""
    cells = split_cells(sheet.terms_line) if sheet.terms_line else ()
    middle = find_middle(label)
    centered = (cell for cell in cells if is_centered(cell, middle))
    return next(filter(is_text, centered), None)


def _read_number(document: Document, cell: Text | None, repeated: Text | None) -> None:
    """Reads the number of the document, which the foot repeats."""
    number = document.data.read("invoice_number", cell, convert=parse_code)
    if number and repeated and repeated.text == number:
        document.fixed_text(repeated, number)


def _check_dates(document: Document, dates: dict[str, date]) -> None:
    issued, due = dates.get("issue_date"), dates.get("due_date")
    if issued and due and due < issued:
        document.warn("dates_doubtful", f"The due date {due} is before the issue date {issued}.")


def _parse_words(text: str) -> str | None:
    """Accepts a payment method, which is never a number and has no second label."""
    is_label = any(label.resembles(text) for label in LABELS)
    return None if is_label or re.search("[0-9:]", text) else text
