"""Finds and reads the dates and the payment method, which stand in two columns between two rules.

The date of issue and that of the supply are at the left, the due date and the payment method at the right. In an
unknown language the order tells them apart, if all four are there.
"""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.v0001 import codes, labels
from deterministic_parser.schemas.invoice.billingo.v0001.entries import (
    Field,
    find_label,
    name_by_wording,
    read_entries,
    split_entries,
)
from deterministic_parser.schemas.invoice.billingo.v0001.frame import LEFT, SECOND_LEFT, are_different, is_near
from deterministic_parser.schemas.invoice.billingo.v0001.parties import BUYER_WIDTH, SELLER_WIDTH, parse_words
from deterministic_parser.schemas.invoice.billingo.v0001.title import CONTRADICTION, PROFORMA

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.v0001.entries import Entry
    from deterministic_parser.schemas.invoice.billingo.v0001.reader import Reader

# From the last line of the longer party to the dates. No lines inside a party are that far apart.
PARTIES_TO_DETAILS = 31.9
DISTANCE_TOLERANCE = 1.5
# The first rows of both columns stand at the same height.
SAME_HEIGHT = 1


def _parse_date(entry: Entry) -> date | None:
    return codes.parse_date(entry.joined)


ISSUE_DATE = Field("issue_date", labels.ISSUE_DATE, _parse_date)
PROFORMA_DATE = Field("issue_date", labels.PROFORMA_DATE, _parse_date)
SUPPLY_DATE = Field("supply_date", labels.SUPPLY_DATE, _parse_date)
DUE_DATE = Field("due_date", labels.DUE_DATE, _parse_date)
METHOD = Field("payment_method", labels.PAYMENT_METHOD, parse_words)


class Details(NamedTuple):
    """The rows of both columns."""

    left: Sequence[Entry]
    right: Sequence[Entry]

    @property
    def is_of_proforma(self) -> bool:
        """Tells whether the label of the date of issue is the one that only a proforma has."""
        first = [entry.label.text for entry in self.left[:1]]
        return any(map(labels.PROFORMA_DATE.is_known, first))


def find_details_top(head: Text) -> float | None:
    """Finds the top of the details, which are the first text after a wide space below the headings."""
    lines = sorted(head.lines, key=lambda line: line.top)
    for before, after in pairwise(lines):
        if is_near(after.top - before.top, PARTIES_TO_DETAILS, DISTANCE_TOLERANCE):
            return after.top
    return None


def find_details(block: Text) -> Details:
    """Splits the block into the rows of its columns."""
    left, right = block.cut_before(SECOND_LEFT)
    details = Details(
        left=_split_column(left, LEFT, SELLER_WIDTH),
        right=_split_column(right, SECOND_LEFT, BUYER_WIDTH),
    )
    tops = [entries[0].label.top for entries in details if entries]
    # A column that starts lower has something else, or the first row of the other one is not where it must be.
    first = min(tops, default=0)
    is_level = all(is_near(top, first, SAME_HEIGHT) for top in tops)
    return details if is_level else Details((), ())


def read_details(reader: Reader, details: Details, kind: str | None) -> None:
    """Reads each row whose label is certain, and warns if the label of the first date does not fit the kind."""
    if not reader.is_foreign:
        issue_date = PROFORMA_DATE if details.is_of_proforma else ISSUE_DATE
        names = name_by_wording(details.left, (issue_date, SUPPLY_DATE))
        read_entries(reader, details.left, names)
        if kind and issue_date in names and details.is_of_proforma != (kind == PROFORMA):
            wording = details.left[0].label
            message = f'The title says that this is of the kind "{kind}", but "{wording.text}" says something else.'
            reader.document.warn(CONTRADICTION, message, wording)
        read_entries(reader, details.right, name_by_wording(details.right, (DUE_DATE, METHOD)))
    elif _is_certain(details):
        read_entries(reader, details.left, (ISSUE_DATE, SUPPLY_DATE))
        read_entries(reader, details.right, (DUE_DATE, METHOD))
        _warn_about_order(reader, details)


def _warn_about_order(reader: Reader, details: Details) -> None:
    """Says that nothing but the places tells which date is which."""
    dates = (*details.left, details.right[0])
    issue, supply, due = (f'"{entry.label.text}"' for entry in dates)
    message = (
        f"Only their order says that {issue} is the date of issue, {supply} that of the supply and {due} the due date."
    )
    reader.document.warn("dates_by_order", message, details.left[0].label)


def _split_column(column: Text, left: float, width: float) -> Sequence[Entry]:
    lines = [line for line in column.lines if is_near(line.left, left)]
    starts_with_label = bool(lines) and find_label(lines[0]) is not None
    return split_entries(lines, width) if starts_with_label else ()


def _is_certain(details: Details) -> bool:
    """Tells whether there are three dates and words, each with a label of its own."""
    entries = (*details.left, *details.right)
    are_dates = [_parse_date(entry) is not None for entry in entries]
    is_even = len(details.left) == len(details.right)
    is_usual = is_even and are_dates == [True, True, True, False]
    return is_usual and are_different(entry.label for entry in entries)
