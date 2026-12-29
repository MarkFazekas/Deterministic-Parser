"""Reads the details of the payment, which have their labels at the left and their values at the right.

They always stand in the same order: the payment method, the order number, the date of supply, the date of issue, and the
due date in a coloured box. In an unknown language the order tells them apart, if both dates above the box are there.
"""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import COLON
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import ANY_DATE, parse_code, parse_date
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    DUE,
    LINE,
    RIGHT,
    are_wrapped,
    follows,
    is_text,
    is_text_from,
    is_text_to,
    join_word,
    starts_at,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import (
    DETAILS,
    DUE_DATE,
    ISSUE_DATE,
    ORDER_NUMBER,
    PAYMENT_METHOD,
    STATUS,
    SUPPLY_DATE,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import fits
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader

DETAILS_LEFT = 345.2
BOX_LEFT = 349.7
BOX_RIGHT = 557.2
# Of the values.
WIDTH = 125.6
ROW = 14.1
ROW_TO_BOX = 18.5
LONG_VALUE = 1.4
DATES: Mapping[Label, str] = MappingProxyType(
    {SUPPLY_DATE: "supply_date", ISSUE_DATE: "issue_date", DUE_DATE: "due_date"}
)
BY_ORDER = "The labels of the dates are not known, so only their order tells the supply and the issue date apart."


class Detail(NamedTuple):
    """A label and the lines of its value."""

    label: Text
    parts: Lines

    @property
    def is_box(self) -> bool:
        """Tells whether this is the row in the coloured box."""
        return starts_at(self.label, BOX_LEFT)

    @property
    def is_date(self) -> bool:
        """Tells whether the value is a date."""
        dates = [parse_date(part.text) for part in self.parts]
        return len(dates) == 1 and dates[0] is not None

    def add_line(self, line: Text) -> Detail:
        """Adds a line to the value."""
        return self._replace(parts=(*self.parts, line))


def find_details(lines: Lines) -> Sequence[Detail]:
    """Finds the rows from the top, as long as each stands where it must."""
    details: list[Detail] = []
    for line in lines:
        detail = _split_row(line)
        is_next = _is_next(details, detail) if detail else _add_rest(details, line)
        if not is_next:
            break
        if detail:
            details.append(detail)
    return details


def read_details(reader: Reader, details: Sequence[Detail]) -> None:
    """Reads each row whose label is certain."""
    labels = _name_by_place(details) if reader.is_foreign else _name_by_wording(details)
    for detail, label in zip(details, labels, strict=False):
        if label and _read_value(reader, detail, label):
            reader.claim(detail.label, label)
    if reader.is_foreign and labels:
        _warn_of_dates(reader.document, details[-3:-1])


def _warn_of_dates(document: Document, dates: Sequence[Detail]) -> None:
    """Warns if only the usual order tells the date of supply from the date of issue."""
    supply, issue = [detail.label for detail in dates]
    if SUPPLY_DATE.is_known(supply.text) or ISSUE_DATE.is_known(issue.text):
        return
    document.warn("dates_by_order", BY_ORDER, supply)


def _split_row(line: Text) -> Detail | None:
    """Splits a line into a label and a value, if both are there and stand at their edges."""
    cells = line.cells
    if len(cells) != 2:  # noqa: PLR2004 -- the label and the value
        return None
    label, printed = cells
    detail = Detail(label, [printed])
    if detail.is_box:
        return detail if is_text(label) and is_text_to(printed, BOX_RIGHT, DUE) else None
    is_row = is_text_from(label, DETAILS_LEFT) and is_text_to(printed, RIGHT)
    return detail if is_row else None


def _is_next(details: Sequence[Detail], detail: Detail) -> bool:
    if not details:
        return True
    last = details[-1]
    distance = ROW_TO_BOX if detail.is_box else ROW
    # Below a value of several lines, there is less space.
    distance -= LONG_VALUE if len(last.parts) > 1 else 0
    # The value is up to a fifth of a point higher than its label.
    lowest = last.parts[-1]
    return not last.is_box and follows(lowest, detail.label, distance)


def _add_rest(details: list[Detail], line: Text) -> bool:
    """Adds a line to the last value if it is the rest of it, which had no space above, and tells whether it is."""
    if not details or details[-1].is_box:
        return False
    above = details[-1].parts[-1]
    is_part = is_text_to(line, RIGHT) and follows(above, line, LINE)
    is_rest = is_part and are_wrapped((above, line), WIDTH)
    if is_rest:
        details.append(details.pop().add_line(line))
    return is_rest


def _name_by_wording(details: Sequence[Detail]) -> Sequence[Label | None]:
    """Finds the known labels. If they are not in the usual order, nothing is certain."""
    names = [_find_known(detail) for detail in details]
    found = [name for name in names if name]
    return names if found == [label for label in DETAILS if label in found] else ()


def _find_known(detail: Detail) -> Label | None:
    # Only the due date stands in the box.
    possible = (DUE_DATE,) if detail.is_box else DETAILS[:-1]
    known = [label for label in possible if label.is_known(detail.label.text)]
    return known[0] if known else None


def _name_by_place(details: Sequence[Detail]) -> Sequence[Label | None]:
    """Names the rows by their places, if there are as many dates as the layout prints in every document."""
    are_dates = [detail.is_date for detail in details]
    wordings = {detail.label.text for detail in details}
    # The same wording cannot be two labels.
    if len(wordings) < len(details) or not _has_box(details):
        return ()
    if are_dates == [False, True, True, True]:
        return (PAYMENT_METHOD, SUPPLY_DATE, ISSUE_DATE, DUE_DATE)
    return DETAILS if are_dates == [False, False, True, True, True] else ()


def _has_box(details: Sequence[Detail]) -> bool:
    return bool(details) and details[-1].is_box


def _read_value(reader: Reader, detail: Detail, label: Label) -> bool:
    fields = reader.document.data
    if label is PAYMENT_METHOD:
        if not _is_method(join_word(detail.parts, WIDTH)):
            return False
        STATUS.warn_about_method(reader.document, *detail.parts)
        return fields.read("payment_method", *detail.parts) is not None
    if label is ORDER_NUMBER:
        number = parse_code("".join(part.text for part in detail.parts))
        order = fields.read("order_number", *detail.parts, convert=lambda _: number)
        if order is None:
            return False
        warn_about_form(reader.document, detail.parts[0], "an order number", printed=order)
        return True
    return _read_date(reader, detail, DATES[label]) is not None


def _read_date(reader: Reader, detail: Detail, name: str) -> date | None:
    return reader.document.data.read(name, *detail.parts, convert=parse_date)


def _is_method(text: str) -> bool:
    """Tells whether a text is words, and neither a date, a number nor a second label with its value."""
    has_word = fits(r".*[^\W\d_]{2}.*", text)
    return has_word and not fits(f".*(?:{COLON}|{ANY_DATE}).*", text)
