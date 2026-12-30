"""Reads the six cells above the table, each with a label above its value: the numbers, the dates and the payment."""

from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001.frame import (
    SAME_DISTANCE,
    SAME_MIDDLE,
    SAME_SIZE,
    TERM,
    can_go_on,
    cut,
    find_middle,
    follows,
    is_near,
    is_text,
    take_run,
)
from deterministic_parser.schemas.invoice.netfone.v0001.labels import (
    CUSTOMER_NUMBER,
    DUE_DATE,
    INVOICE_NUMBER,
    ISSUE_DATE,
    PAYMENT_METHOD,
    STATUS,
    SUPPLY_DATE,
    TERMS,
)
from deterministic_parser.schemas.invoice.netfone.v0001.values import parse_code, parse_date, parse_name
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence
    from datetime import date

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims

    type Convert = Callable[[str], str | date | None]
    type Cell = Sequence[Text]

BORDERS = (34.9, 122.5, 210, 297.5, 385, 471, 560.4)
LINE = 9
# The cells of the originals are up to two points wider in some documents.
SAME_CELL = 2
# From the labels to the header of the table if there is one line of values or none.
TO_TABLE = 28.05
# Of the cell with the way of payment, without the space at its edges.
PAYMENT_WIDTH = 80.4
# Such as "2027/000417" and "AB-27-0417".
USUAL_NUMBER = "[0-9]{4}/[0-9]{1,6}|[A-Z]+-[0-9]{2}-[0-9]{4}"
BY_ORDER = "The labels are not known, so only the order of the dates tells which one is which."

DATES = (SUPPLY_DATE, ISSUE_DATE, DUE_DATE)
FIELDS: Mapping[Label, tuple[str, Convert]] = MappingProxyType(
    {
        CUSTOMER_NUMBER: ("customer_number", parse_code),
        SUPPLY_DATE: ("supply_date", parse_date),
        ISSUE_DATE: ("issue_date", parse_date),
        DUE_DATE: ("due_date", parse_date),
        PAYMENT_METHOD: ("payment_method", parse_name),
        INVOICE_NUMBER: ("invoice_number", parse_code),
    }
)


class Terms(NamedTuple):
    """The labels, and the lines of the value below each of them."""

    labels: Sequence[Text]
    columns: Sequence[Cell]
    top: float

    def find(self, label: Label) -> Text | None:
        """Finds the value of a label, if it is on one line."""
        lines = self.columns[TERMS.index(label)]
        return lines[0] if len(lines) == 1 else None


def find_terms(region: Text, table_top: float) -> Terms | None:
    """Finds the cells. The place of the table shows whether a line is missing or is too many."""
    lines = [line for line in region.lines if is_near(line.size, TERM, SAME_SIZE)]
    labels = _find_labels(lines[0]) if lines else ()
    if not labels:
        return None
    rows = take_run(lines, LINE)[1:]
    more_lines = max(0, len(rows) - 1)
    expected = lines[0].top + LINE * more_lines + TO_TABLE
    if not is_near(table_top, expected, SAME_DISTANCE):
        return None
    cells = [_split_cells(row) for row in rows]
    columns = [_find_column(cells, *pair) for pair in enumerate(labels)]
    return Terms(labels, columns, lines[0].top)


def _split_cells(line: Text) -> Sequence[Text]:
    """Splits a line into its six cells, or into nothing if a text is in two of them."""
    return cut(line, BORDERS[1:-1]) or ()


def _find_labels(line: Text) -> Sequence[Text]:
    """Finds the six labels, or nothing if one of them is missing."""
    middles = [sum(pair) / 2 for pair in pairwise(BORDERS)]
    pairs = zip(_split_cells(line), middles, strict=False)
    labels = [cell for cell, middle in pairs if _is_around(cell, middle, SAME_CELL)]
    return labels if len(labels) == len(TERMS) else ()


def _find_column(rows: Iterable[Sequence[Text]], place: int, label: Text) -> Cell:
    """Finds the lines that stand exactly below the middle of a label."""
    column = [cells[place] for cells in rows if cells]
    middle = find_middle(label)
    return [cell for cell in column if _is_around(cell, middle, SAME_MIDDLE)]


def _is_around(cell: Text, middle: float, tolerance: float) -> bool:
    return is_text(cell, TERM) and is_near(find_middle(cell), middle, tolerance)


def read_terms(claims: Claims, terms: Terms) -> Sequence[str]:
    """Reads the cells, and returns the names of those that are empty."""
    empty = []
    dates: dict[Label, str | date] = {}
    cells = zip(TERMS, terms.labels, terms.columns, strict=True)
    for label, printed, lines in cells:
        if not claims.label(printed, label):
            continue
        answer = _read_term(claims, label, lines)
        if not lines:
            empty.append(label.role)
        if answer and label in DATES:
            dates[label] = answer
    _check_dates(claims, dates, terms.labels[0].page)
    _warn_about_doubts(claims, terms)
    return empty


def _warn_about_doubts(claims: Claims, terms: Terms) -> None:
    method = terms.columns[TERMS.index(PAYMENT_METHOD)]
    if method:
        STATUS.warn_about_method(claims.document, *method)
    number = terms.find(INVOICE_NUMBER)
    if number:
        # The numbers of customers, contracts and phones are printed twice, but this one only once.
        warn_about_form(claims.document, number, "an invoice number", USUAL_NUMBER)


def _read_term(claims: Claims, label: Label, lines: Cell) -> str | date | None:
    if not lines or not _is_one_text(label, lines):
        return None
    name, convert = FIELDS[label]
    return claims.document.data.read(name, *lines, convert=convert)


def _check_dates(claims: Claims, dates: Mapping[Label, str | date], page: int) -> None:
    """Warns if the dates can be other ones than they seem: in an unknown language, and in an unusual order."""
    if claims.is_foreign and dates:
        claims.document.warn("dates_by_order", BY_ORDER, page)
    issued, due = dates.get(ISSUE_DATE), dates.get(DUE_DATE)
    # In the ISO form, the order of the texts is that of the dates.
    if issued and due and str(due) < str(issued):
        claims.document.warn("dates_doubtful", f"The due date {due} is before the invoice date {issued}.", page)


def _is_one_text(label: Label, lines: Cell) -> bool:
    """Tells whether each line is the rest of the one above it. Only the way of payment is long enough for that."""
    pairs = list(pairwise(lines))
    if pairs and label != PAYMENT_METHOD:
        return False
    are_near = all(follows(*pair, LINE) for pair in pairs)
    return are_near and all(can_go_on(*pair, PAYMENT_WIDTH) for pair in pairs)
