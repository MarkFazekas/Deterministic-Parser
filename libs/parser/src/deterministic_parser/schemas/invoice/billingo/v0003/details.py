"""Finds and reads the dates and the payment method, which stand in a band of four columns with a label above each.

Each column has its place, also if another one is empty. In an unknown language that place tells the dates apart, if all
four are there.
"""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.entries import (
    PAYMENT_METHOD,
    Entry,
    Field,
    parse_date,
    parse_words,
    read_entries,
)
from deterministic_parser.schemas.invoice.billingo.geometry import (
    are_different,
    follows,
    is_near,
    is_text,
    is_text_from,
    is_wrapped,
)
from deterministic_parser.schemas.invoice.billingo.titles import CONTRADICTION
from deterministic_parser.schemas.invoice.billingo.v0003 import labels
from deterministic_parser.schemas.invoice.billingo.v0003.frame import LINE, TINY, USUAL
from deterministic_parser.schemas.invoice.billingo.v0003.title import PROFORMA

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

LEFTS = (44.4, 183, 305.5, 444.1)
LABEL_TO_VALUE = 9.2
# Of the last column.
WIDTH = 111.8

ISSUE_DATE = Field("issue_date", labels.ISSUE_DATE, parse_date)
PROFORMA_DATE = Field("issue_date", labels.PROFORMA_DATE, parse_date)
SUPPLY_DATE = Field("supply_date", labels.SUPPLY_DATE, parse_date)
DUE_DATE = Field("due_date", labels.DUE_DATE, parse_date)
METHOD = Field(PAYMENT_METHOD, labels.PAYMENT_METHOD, partial(parse_words, labels.SEPARATE_LABELS))


class Details(NamedTuple):
    """The columns that are not empty, each with its number."""

    columns: Sequence[tuple[int, Entry]]

    @property
    def entries(self) -> Sequence[Entry]:
        """The labels and values without the numbers of their columns."""
        return [entry for _, entry in self.columns]

    @property
    def is_certain(self) -> bool:
        """Tells whether there are three dates and words, each with a label of its own."""
        dates = map(parse_date, self.entries)
        are_dates = [day is not None for day in dates]
        names = [entry.label for entry in self.entries]
        return are_dates == [True, True, True, False] and are_different(names)


def find_details_labels(body: Text) -> Text | None:
    """Finds the line with the labels, which is the only one whose parts all stand at the edges of these columns."""
    return next(filter(_are_labels, body.lines), None)


def find_details(line: Text, below: Text) -> Details:
    """Finds the value below each label."""
    places = map(_find_place, line.cells)
    entries = [_find_entry(label, below) for label in line.cells]
    return Details(list(zip(places, entries, strict=True)))


def read_details(reader: Reader, details: Details, kind: str | None) -> None:
    """Reads each column whose label is certain, and warns if the label of the first date does not fit the kind."""
    if reader.is_foreign and not details.is_certain:
        return
    names = [_name(reader, place, entry) for place, entry in details.columns]
    read_entries(reader, details.entries, names)
    if reader.is_foreign:
        _warn_about_order(reader, details)
    elif kind:
        _check_first_date(reader, details, kind)


def _check_first_date(reader: Reader, details: Details, kind: str) -> None:
    other = labels.ISSUE_DATE if kind == PROFORMA else labels.PROFORMA_DATE
    for place, entry in details.columns:
        wording = entry.label
        if place == 0 and other.is_known(wording.text):
            message = f'The title says that this is of the kind "{kind}", but "{wording.text}" says something else.'
            reader.document.warn(CONTRADICTION, message, wording)


def _warn_about_order(reader: Reader, details: Details) -> None:
    """Says that nothing but the places tells which date is which."""
    wordings = [entry.label.text for entry in details.entries]
    issue, supply, due, _ = (f'"{wording}"' for wording in wordings)
    message = (
        f"Only their order says that {issue} is the date of issue, {supply} that of the supply and {due} the due date."
    )
    reader.document.warn("dates_by_order", message, details.entries[0].label)


def _name(reader: Reader, place: int, entry: Entry) -> Field | None:
    """Names a column by its place. In a known language, its label has to be the one of this place."""
    is_of_proforma = labels.PROFORMA_DATE.is_known(entry.label.text)
    first = PROFORMA_DATE if is_of_proforma else ISSUE_DATE
    field = (first, SUPPLY_DATE, DUE_DATE, METHOD)[place]
    is_certain = reader.is_foreign or field.label.is_known(entry.label.text)
    return field if is_certain else None


def _are_labels(line: Text) -> bool:
    return all(map(_is_label, line.cells))


def _is_label(cell: Text) -> bool:
    return any(is_text_from(cell, left, TINY) for left in LEFTS)


def _find_place(label: Text) -> int:
    """Finds the number of the column in which a label stands."""
    are_near = [is_near(label.left, left) for left in LEFTS]
    return are_near.index(True)


def _find_entry(label: Text, below: Text) -> Entry:
    """Takes the lines of a value. Only one that had no space for the next word goes on."""
    parts: list[Text] = []
    for cell in below.cells:
        is_in_column = is_near(cell.left, label.left) and is_text(cell, USUAL)
        if is_in_column and _is_next(label, parts, cell):
            parts.append(cell)
    return Entry(label, parts, parts)


def _is_next(label: Text, parts: Lines, cell: Text) -> bool:
    if not parts:
        return follows(label, cell, LABEL_TO_VALUE)
    last = parts[-1]
    return follows(last, cell, LINE) and is_wrapped(last, cell, WIDTH)
