"""Finds the items below the header of the table, and the totals below them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.tensoft.v0001.frame import (
    BOLD,
    LEFT,
    LINE,
    RAISED,
    USUAL,
    ends_at,
    follows,
    goes_on,
    is_one_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import (
    PRICE_RIGHT,
    RIGHT,
    UNIT_LEFT,
    split_amounts,
    split_quantity,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.tensoft.v0001.sheet import Amounts, Sheet

    type Lines = Sequence[Text]

IDENTIFIER_LEFT = 283.5
TOTALS_LEFT = 246.6
# Between a label and its amount, which is wide enough for each of them.
TOTALS_MIDDLE = 420
NAME_WIDTH = 229
IDENTIFIER_WIDTH = 278
UNIT_WIDTH = 56

# From the baseline of one line to that of the next.
TO_ITEMS = 24.6
TO_RATES = 14.8
TO_TOTALS = 19.8
TO_TOTALS_WITHOUT_ITEMS = 34.5
TO_PAYABLE = 30.1
TO_NOTE = 19.8


class Numbers(NamedTuple):
    """The line with the numbers of an item."""

    quantity: Text
    # Empty if there is none.
    unit: Text
    unit_price: Text
    amounts: Amounts


class Row(NamedTuple):
    """An item."""

    names: Lines
    identifier: Lines
    numbers: Numbers
    # The lines on which a long unit goes on.
    more_units: Lines = ()

    @property
    def units(self) -> Lines:
        """All lines of the unit."""
        return (self.numbers.unit, *self.more_units) if self.numbers.unit else ()


class Total(NamedTuple):
    """A label with an amount."""

    label: Text
    amount: Text


class RateRow(NamedTuple):
    """The amounts of all items with the same rate."""

    label: Text
    amounts: Amounts


class Closing(NamedTuple):
    """All below the items."""

    rates: Sequence[RateRow]
    # The net amount, the VAT and the gross amount.
    totals: Sequence[Total]
    payable: Total
    note: Lines


class Body(NamedTuple):
    """The items of all pages and what stands below them."""

    rows: Sequence[Row]
    closing: Closing | None
    # Whether a line among the items is in none of them. It may be an item too, and then the sums say nothing.
    has_unread_line: bool

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        if self.closing:
            yield from (row.label for row in self.closing.rates)
            yield from (total.label for total in self.closing.totals)
            yield self.closing.payable.label


def find_body(sheets: Sequence[Sheet]) -> Body:
    """Finds the items of each page and the totals. No item goes on at the next page.

    What stands on a page below the totals or behind it stays a leftover, unless it is the note.
    """
    rows: list[Row] = []
    has_unread_line = False
    for sheet in sheets:
        items, others = _split_at_closing(sheet.lines)
        finder = _RowFinder(sheet.header_line)
        for line in items:
            finder.add(line)
        rows += finder.rows
        has_unread_line = has_unread_line or finder.has_unread_line
        if others:
            closing = _find_closing(finder.above, others, has_items=bool(items))
            return Body(rows, closing, has_unread_line)
    return Body(rows, None, has_unread_line)


class _RowFinder:
    """Puts the lines of a page together to items."""

    def __init__(self, header_line: Text) -> None:
        self.rows: list[Row] = []
        self.above = header_line
        self._distance = TO_ITEMS
        # The lines of the item whose numbers have not come yet, each with its name and its identifier.
        self._texts: list[tuple[Text, Text]] = []
        self._is_any_unread = False

    @property
    def has_unread_line(self) -> bool:
        """Tells whether a line is no part of an item, or an item has no numbers."""
        return self._is_any_unread or bool(self._texts)

    def add(self, line: Text) -> None:
        """Adds the next line."""
        is_in_place = follows(self.above, line, self._distance)
        self.above = line
        self._distance = LINE
        texts = _split_texts(line)
        if is_in_place and texts:
            self._texts.append(texts)
            return
        is_read = is_in_place and (self._end_row(line) or self._add_unit(line))
        if not is_read:
            self._is_any_unread = True
            self._texts = []

    def _end_row(self, line: Text) -> bool:
        numbers = _split_numbers(line)
        if numbers is None or not self._texts:
            return False
        names = [name for name, _ in self._texts if name]
        identifier = tuple(part for _, part in self._texts if part)
        # Both start on the first line.
        first_name, first_part = self._texts[0]
        if not first_name or not is_one_text(names, NAME_WIDTH):
            return False
        is_whole = bool(first_part) and is_one_text(identifier, IDENTIFIER_WIDTH)
        self.rows.append(Row(names, identifier if is_whole else (), numbers))
        self._texts = []
        return True

    def _add_unit(self, line: Text) -> bool:
        """Adds the rest of a unit that is too long for its column."""
        if self._texts or not self.rows or not starts_at(line, UNIT_LEFT, USUAL):
            return False
        last = self.rows[-1]
        units = last.units
        if not units or not goes_on(units[-1], line, UNIT_WIDTH):
            return False
        more_units = (*last.more_units, line)
        self.rows[-1] = last._replace(more_units=more_units)
        return True


def _split_texts(line: Text) -> tuple[Text, Text] | None:
    """Splits a line with a part of a description, of an identifier or of both."""
    name, identifier = line.cut_before(IDENTIFIER_LEFT)
    if not name and not identifier:
        return None
    is_name = not name or starts_at(name, LEFT, BOLD)
    is_identifier = not identifier or starts_at(identifier, IDENTIFIER_LEFT, BOLD)
    return (name, identifier) if is_name and is_identifier else None


def _split_numbers(line: Text) -> Numbers | None:
    """Splits a line with the numbers of an item, of which only the unit can be missing."""
    names, others = line.cut_after(PRICE_RIGHT)
    amounts = split_amounts(others, RIGHT, USUAL)
    counted = split_quantity(names, USUAL)
    if amounts is None or counted is None:
        return None
    return Numbers(*counted, amounts)


def _split_at_closing(lines: Lines) -> tuple[Lines, Lines]:
    """Splits the lines above the first one of the totals. Without one, the second part is empty."""
    for place, line in enumerate(lines):
        if _split_rate(line) or _split_total(line, BOLD):
            return lines[:place], lines[place:]
    return lines, ()


def _split_rate(line: Text) -> RateRow | None:
    label, others = line.cut_after(PRICE_RIGHT)
    amounts = split_amounts(others, RIGHT, BOLD)
    if amounts is None or not starts_at(label, LEFT, BOLD):
        return None
    return RateRow(label, amounts)


def _split_total(line: Text, size: float) -> Total | None:
    label, amount = line.cut_after(TOTALS_MIDDLE)
    is_total = starts_at(label, TOTALS_LEFT, size) and ends_at(amount, RIGHT, size)
    return Total(label, amount) if is_total else None


def _find_closing(above: Text, lines: Lines, *, has_items: bool) -> Closing | None:
    """Finds the totals. If one is missing or stands elsewhere, nobody can tell what the others are."""
    rates = _find_rates(above, lines)
    if has_items != bool(rates):
        return None
    last = lines[len(rates) - 1] if rates else above
    others = lines[len(rates) :]
    distances = (TO_TOTALS if rates else TO_TOTALS_WITHOUT_ITEMS, LINE, LINE, TO_PAYABLE)
    count = len(distances)
    if not _are_in_place((last, *others[:count]), distances):
        return None
    below = count - 1
    found = (_split_total(line, BOLD) for line in others[:below])
    totals = [total for total in found if total]
    payable = _split_total(others[below], RAISED)
    if payable is None or len(totals) != below:
        return None
    note = _find_note(others[below], others[count:])
    return Closing(rates, totals, payable, note)


def _are_in_place(lines: Lines, distances: Sequence[float]) -> bool:
    """Tells whether each line stands at its distance below the one above it, and none is missing."""
    above, *others = lines
    if len(others) != len(distances):
        return False
    for line, distance in zip(others, distances, strict=True):
        if not follows(above, line, distance):
            return False
        above = line
    return True


def _find_rates(above: Text, lines: Lines) -> Sequence[RateRow]:
    rates: list[RateRow] = []
    distance = TO_RATES
    for line in lines:
        rate = _split_rate(line)
        if rate is None or not follows(above, line, distance):
            break
        rates.append(rate)
        above, distance = line, LINE
    return rates


def _find_note(above: Text, lines: Lines) -> Lines:
    """Takes the lines of the note, in which a line can be empty."""
    note: list[Text] = []
    for line in lines:
        is_near = bool(note) and follows(above, line)
        is_in_place = is_near or follows(above, line, TO_NOTE)
        if not is_in_place or not starts_at(line, LEFT, BOLD):
            break
        note.append(line)
        above = line
    return note
