"""Finds the items below the header of the table, and the summary below them."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.innvoice.v0001.frame import (
    INDENTED,
    LARGE,
    LEFT,
    NAME_RIGHT,
    RIGHT,
    ends_at,
    follows,
    split_by_left,
    split_by_right,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

COLUMN_LEFTS = (LEFT, 205.3, 255.2, 305.2, 355.1, 405.1, 455, 504.9)
COLUMN_RIGHTS = (246.9, 296.9, 346.8, 396.8, 446.7, 496.7, RIGHT)
SUMMARY_RIGHTS = (285.1, 370, 455, RIGHT)
# The values of a rate end beside their headers, but not in the last column.
RATE_RIGHTS = (291.9, 376.8, 461.7, RIGHT)
TOTAL_RIGHTS = SUMMARY_RIGHTS[1:]
# Between the label of the total and its amounts.
TOTAL_GAP = 210

# From the top of one line to the top of the next.
NEXT_LINE = 8.8
TO_NOTE = 11.2
TO_RATE = 16.3
NEXT_RATE = 14.7
TO_TOTAL = 22.4
TO_TOTAL_WITHOUT_RATES = 23.3
TO_PAYABLE = 37.1
TO_AMOUNT = 18.6
TO_WORDS = 25.9


class Cells(NamedTuple):
    """The numbers of an item, from left to right."""

    quantity: Text
    unit: Text
    unit_price: Text
    net: Text
    vat_rate: Text
    vat: Text
    gross: Text

    @property
    def sums(self) -> Sequence[Text]:
        """The net amount, its VAT and the gross amount, between which the rate stands."""
        return (self.net, self.vat, self.gross)


class Row(NamedTuple):
    """An item."""

    cells: Cells
    names: Sequence[Text]
    notes: Sequence[Text] = ()

    @property
    def lines(self) -> Sequence[Text]:
        """All lines of the texts."""
        return (*self.names, *self.notes)

    @property
    def last_line(self) -> Text:
        """The lowest line of the texts, from which the distance to the next one counts."""
        return self.lines[-1]


class Amounts(NamedTuple):
    """A row of the summary: a rate or the label of the total, and three amounts."""

    name: Text
    net: Text
    vat: Text
    gross: Text


class Summary(NamedTuple):
    """All parts below the items but the notes."""

    header: Sequence[Text]
    rates: Sequence[Amounts]
    total: Amounts
    payable: Text
    amount: Text
    words: Text | None


class Body(NamedTuple):
    """The table on all pages with the summary, and the lines below it."""

    headers: Sequence[Sequence[Text]]
    rows: Sequence[Row]
    summary: Summary | None
    below: Sequence[Text]
    # Whether a line among the items is in none of them. It may be an item too, and then the sums say nothing.
    has_unread_line: bool
    # The numbers of the pages that have items below no header.
    pages_without_header: Sequence[int]

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        for header in self.headers:
            yield from header
        if self.summary:
            yield from self.summary.header
            yield from (self.summary.total.name, self.summary.payable)


def find_body(parts: Sequence[Text]) -> Body:
    """Finds everything from the first header on, given what each page has below its top and above its last line.

    No item goes on at the next page, and each page with items repeats the header. What stands on a page below the
    summary or behind it stays a leftover, unless it is a note.
    """
    headers: list[Sequence[Text]] = []
    rows: list[Row] = []
    unread_count = 0
    incomplete: list[int] = []
    for part in parts:
        header, lines = _find_header(part)
        if header:
            headers.append(header)
        items, others = _split_at_summary(lines)
        found = _find_rows(items)
        rows += found
        unread_count += _count_unread(items, found)
        if found and not header:
            incomplete.append(part.page)
        if others:
            return Body(headers, rows, *_find_summary(others), unread_count > 0, incomplete)
    return Body(headers, rows, None, (), unread_count > 0, incomplete)


def _count_unread(lines: Sequence[Text], rows: Sequence[Row]) -> int:
    used = [line for row in rows for line in row.lines]
    return len(lines) - len(used)


def _find_header(part: Text) -> tuple[Sequence[Text], Sequence[Text]]:
    """Finds the labels of the columns, some of which go on on a second line, and returns the lines below them.

    The page of a summary without items has no header, and then all its lines are returned.
    """
    lines = part.lines
    labels = split_by_left(lines[0], COLUMN_LEFTS) if lines else ()
    if not labels or not all(labels):
        return (), lines
    others = _find_second_header(lines)
    if not others:
        return labels, lines[1:]
    pairs = zip(labels, others, strict=True)
    return [part.pick(pair) for pair in pairs], lines[2:]


def _find_second_header(lines: Sequence[Text]) -> Sequence[Text]:
    for first, second in pairwise(lines[:2]):
        if follows(first, second, NEXT_LINE):
            return split_by_left(second, COLUMN_LEFTS)
    return ()


def _find_rows(lines: Sequence[Text]) -> Sequence[Row]:
    """Finds the items. A line that neither starts one nor follows its texts is in none of them."""
    rows: list[Row] = []
    for line in lines:
        name, numbers = line.cut_after(NAME_RIGHT)
        cells = split_by_right(numbers, COLUMN_RIGHTS)
        if cells and starts_at(name, INDENTED):
            rows.append(Row(Cells(*cells), (name,)))
        elif rows and name == line:
            rows[-1] = _continue(rows[-1], line)
    return rows


def _continue(row: Row, line: Text) -> Row:
    """Adds a line to the description or to the note below it, if it stands where the next one of them does."""
    above = row.last_line
    if starts_at(line, INDENTED):
        is_note = not row.notes and follows(above, line, TO_NOTE)
        return row._replace(notes=(line,)) if is_note else row
    if not starts_at(line, LEFT) or not follows(above, line, NEXT_LINE):
        return row
    if row.notes:
        return row._replace(notes=(*row.notes, line))
    return row._replace(names=(*row.names, line))


def _split_at_summary(lines: Sequence[Text]) -> tuple[Sequence[Text], Sequence[Text]]:
    """Splits the lines above the header of the summary. Without one, the second part is empty."""
    for place, line in enumerate(lines):
        if split_by_right(line, SUMMARY_RIGHTS):
            return lines[:place], lines[place:]
    return lines, ()


def _find_summary(lines: Sequence[Text]) -> tuple[Summary | None, Sequence[Text]]:
    """Finds the parts from the header on, and returns the lines below them.

    If one is missing or stands elsewhere, nobody can tell what the others are.
    """
    header, *rest = lines
    rates = _find_rates(header, rest)
    above = lines[len(rates)]
    others = rest[len(rates) :]
    count = len(Closing._fields)
    if len(others) < count:
        return None, ()
    closing = Closing(*others[:count])
    total = _split_total(closing.total)
    is_in_place = _is_in_place(above, closing, has_rates=bool(rates))
    if total is None or not is_in_place:
        return None, ()
    return (
        Summary(
            header=split_by_right(header, SUMMARY_RIGHTS),
            rates=rates,
            total=total,
            payable=closing.payable,
            amount=closing.amount,
            words=closing.words if ends_at(closing.words, RIGHT) else None,
        ),
        others[count:],
    )


def _find_rates(header: Text, lines: Sequence[Text]) -> Sequence[Amounts]:
    rates: list[Amounts] = []
    above, distance = header, TO_RATE
    for line in lines:
        cells = split_by_right(line, RATE_RIGHTS)
        if not cells or not follows(above, line, distance):
            break
        rates.append(Amounts(*cells))
        above, distance = line, NEXT_RATE
    return rates


class Closing(NamedTuple):
    """The lines below the rates."""

    total: Text
    payable: Text
    amount: Text
    words: Text


def _is_in_place(above: Text, closing: Closing, *, has_rates: bool) -> bool:
    """Tells whether the lines have the distances and the right edge of the layout."""
    to_total = TO_TOTAL if has_rates else TO_TOTAL_WITHOUT_RATES
    distances = (to_total, TO_PAYABLE, TO_AMOUNT, TO_WORDS)
    pairs = zip((above, *closing), closing, distances, strict=False)
    if not all(follows(*pair) for pair in pairs):
        return False
    return ends_at(closing.payable, RIGHT) and ends_at(closing.amount, RIGHT, LARGE)


def _split_total(line: Text) -> Amounts | None:
    name, numbers = line.cut_after(TOTAL_GAP)
    cells = split_by_right(numbers, TOTAL_RIGHTS)
    if not cells or not starts_at(name, LEFT):
        return None
    return Amounts(name, *cells)
