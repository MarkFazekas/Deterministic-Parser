"""Finds the parts of a page: the row of the dates, the header of the table and the last lines."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.tensoft.v0001.frame import (
    BOLD,
    LEFT,
    LINE,
    RAISED,
    USUAL,
    ends_at,
    follows,
    is_centered,
    is_one_text,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text

    type Lines = tuple[Text, ...]
    type Split = Callable[[Text], Lines]

# The middles of the six columns with the payment method, the dates and the number.
TERM_MIDDLES = (70.9, 148.8, 226.8, 311.9, 402.7, 510.3)
COLUMNS = range(len(TERM_MIDDLES))
# Those of the payment method and of the number, which can have more than one line.
WIDTHS: Mapping[int, float] = MappingProxyType({0: 81, COLUMNS[-1]: 110})
TO_HEADER = 14.8

UNIT_LEFT = 133.2
RATE_LEFT = 351.9
QUANTITY_RIGHT = 119.2
PRICE_RIGHT = 266.7
NET_RIGHT = 346
VAT_RIGHT = 459.5
# That of the amounts. The header of the column ends further to the left.
RIGHT = 567.4
GROSS_LABEL_RIGHT = 559

FOOT_MIDDLE = 297.7
# The top of the last line, which has no lines below it.
FOOT_TOP = 807


class Amounts(NamedTuple):
    """The last four columns of the table."""

    net: Text
    rate: Text
    vat: Text
    gross: Text


class Entry(NamedTuple):
    """The payment method, a date or the number of the invoice, below its label."""

    label: Text
    # Empty if one of the lines can be something else.
    lines: Lines


class Sheet(NamedTuple):
    """The parts of a page."""

    # All above the row of the dates.
    top: Text
    # The six in this row.
    terms: Sequence[Entry]
    # The labels of the columns.
    header: Sequence[Text]
    # The line of the last labels, from which the distances of the table count.
    header_line: Text
    # Those between the header and the last lines.
    lines: Lines
    foot: Lines


def find_sheet(page: Text) -> Sheet | None:
    """Finds the parts, or nothing if a page has no complete header, which each page of the layout repeats."""
    foot = _find_foot(page.lines)
    lines = [line for line in page.lines if line not in foot]
    labels_at = _find_place(lines, _split_terms)
    header_at = _find_place(lines, _split_header)
    if labels_at is None or header_at is None or header_at <= labels_at + 1:
        return None
    first = lines[header_at - 1]
    second, *below = lines[header_at:]
    if not starts_at(first, LEFT, BOLD) or not follows(first, second):
        return None
    above = page.pick(lines[:labels_at])
    printed = lines[labels_at : header_at - 1]
    columns = _split_header(second)
    return Sheet(
        top=above,
        terms=_find_terms(printed, first),
        header=(first, *columns),
        header_line=second,
        lines=tuple(below),
        foot=foot,
    )


def _find_place(lines: Sequence[Text], split_line: Split) -> int | None:
    """Finds the first line that can be split into the parts of its kind."""
    found = (place for place, line in enumerate(lines) if split_line(line))
    return next(found, None)


def split_amounts(cells: Text, right: float, size: float) -> Amounts | None:
    """Splits the last four columns, or returns nothing if one is missing or stands elsewhere.

    The net amount and the rate are so near to each other that they look like one text. The edges of both tell them
    apart, because the one ends and the other starts at the same place in every row.
    """
    net, others = cells.cut_after(NET_RIGHT)
    middle, gross = others.cut_after(VAT_RIGHT)
    rate = next(iter(middle.cells), middle)
    vat = middle.leave_out(rate)
    are_at_places = (
        ends_at(net, NET_RIGHT, size),
        starts_at(rate, RATE_LEFT, size),
        ends_at(vat, VAT_RIGHT, size),
        ends_at(gross, right, size),
    )
    return Amounts(net, rate, vat, gross) if all(are_at_places) else None


def split_quantity(cells: Text, size: float) -> tuple[Text, Text, Text] | None:
    """Splits the first three columns, or returns nothing if one stands elsewhere. The one of the unit can be empty."""
    quantity, others = cells.cut_after(QUANTITY_RIGHT)
    price = others.cells[-1] if others else others
    unit = others.leave_out(price)
    are_at_right = ends_at(quantity, QUANTITY_RIGHT, size) and ends_at(price, PRICE_RIGHT, size)
    is_unit = not unit or starts_at(unit, UNIT_LEFT, size)
    return (quantity, unit, price) if are_at_right and is_unit else None


def _split_terms(line: Text) -> Lines:
    cells = line.cells
    if len(cells) != len(TERM_MIDDLES):
        return ()
    for cell, middle in zip(cells, TERM_MIDDLES, strict=True):
        if not is_centered(cell, middle, USUAL):
            return ()
    return cells


def _split_header(line: Text) -> Lines:
    names, others = line.cut_after(PRICE_RIGHT)
    amounts = split_amounts(others, GROSS_LABEL_RIGHT, BOLD)
    counted = split_quantity(names, BOLD)
    if amounts is None or counted is None:
        return ()
    return (*counted, *amounts) if all(counted) else ()


def _find_terms(printed: Sequence[Text], header: Text) -> Sequence[Entry]:
    """Finds the values below the labels, and nothing if the lines do not fill the place down to the header."""
    labels, *lines = printed
    # There is always room for one line.
    last = printed[-1]
    distance = TO_HEADER if lines else TO_HEADER + LINE
    found = lines if follows(last, header, distance) else ()
    entries = [_find_entry(labels, found, column) for column in COLUMNS]
    return list(map(Entry, _split_terms(labels), entries, strict=True))


def _find_entry(labels: Text, lines: Sequence[Text], column: int) -> Lines:
    """Finds the lines of a value. Only the payment method and the number can have more than one."""
    middle = TERM_MIDDLES[column]
    size = RAISED if column == COLUMNS[-1] else BOLD
    cells = [cell for line in lines for cell in line.cells]
    found = tuple(cell for cell in cells if is_centered(cell, middle, size))
    if not found or not follows(labels, found[0]):
        return ()
    width = WIDTHS.get(column, 0)
    is_long = width > 0 and is_one_text(found, width)
    return found if is_long or len(found) == 1 else ()


def _find_foot(lines: Sequence[Text]) -> Lines:
    """Finds the lines at the bottom, in the middle, from the last one upwards."""
    return tuple(reversed(tuple(_list_foot(lines))))


def _list_foot(lines: Sequence[Text]) -> Iterator[Text]:
    below: Text | None = None
    for line in reversed(lines):
        difference = abs(line.top - FOOT_TOP)
        is_in_place = follows(line, below) if below else difference <= 1
        if not is_in_place or not is_centered(line, FOOT_MIDDLE, USUAL):
            return
        yield line
        below = line
