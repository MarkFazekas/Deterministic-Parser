"""Finds the sums below the table: a row for each rate of the VAT, their sum, and the amount to pay."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001.parsing import parse_total
from deterministic_parser.schemas.invoice.billzone.v0001.places import (
    TOTAL,
    do_end_at,
    follows,
    is_near,
    is_text_to,
)
from deterministic_parser.schemas.invoice.billzone.v0001.table import (
    GROSS,
    NET,
    RATE,
    RATE_CURRENCIES,
    VAT,
    Header,
    find_header,
    split_columns,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.parsing import Money
    from deterministic_parser.schemas.invoice.billzone.v0001.places import Distance, Lines
    from deterministic_parser.schemas.invoice.billzone.v0001.table import Cells

# The right edges of the headers, and those of the columns below them.
HEADER_ENDS = (392.2, 457.3, 517.8, 580.5)
SUM_COLUMNS = (NET, VAT, GROSS)
SUM_ENDS = (457.5, 517.8, 580.5)
RATE_COLUMNS = (RATE, *SUM_COLUMNS)
RATE_ENDS = (390.7, *SUM_ENDS)
SUM_RIGHT = 390.7
LABEL_RIGHT = 394
TOTAL_LEFT = 347.75
TOTAL_RIGHT = 578.65
TOP_OF_PAGE = 31.2
# From the top of one line to the top of the next.
ABOVE_HEADER = (17.2, 26)
HEADER_TO_RATE = (35.3, 36.7)
RATE_LINE = (13.6, 15.6)
RATE_TO_SUM = (16.6, 18.2)
HEADER_TO_SUM = (33.9, 35.1)
SUM_TO_TOTAL = (13.3, 16)
# The height of the row of the sum, in which the label stands lower than the numbers.
SUM_HEIGHT = 11.5


class End(NamedTuple):
    """The row of the sum, and the amount to pay."""

    label: Text
    sums: Cells
    total_label: Text
    total: Text
    money: Money


class Totals(NamedTuple):
    """The parts of the sums."""

    header: Header
    rates: Sequence[Cells]
    label: Text
    sums: Cells
    total_label: Text
    total: Text
    money: Money


def find_totals(pages: Sequence[Text], last: Text) -> Totals | None:
    """Finds the sums below the last line of the table, or at the top of the next page."""
    below = pages[last.page - 1].within(top=last.bottom)
    if below:
        return _find_block(below, last)
    others = pages[last.page :]
    return _find_block(others[0], None) if others else None


def _find_block(region: Text, last: Text | None) -> Totals | None:
    header = find_header(region.lines, 0, RATE_CURRENCIES)
    if header is None or not _is_rate_header(header.names):
        return None
    names = header.names
    is_at_top = last is None and is_near(names.top, TOP_OF_PAGE)
    if not is_at_top and not (last and follows(last, names, ABOVE_HEADER)):
        return None
    below = region.within(top=header.currencies.bottom)
    rates = _find_rates(names, below.lines)
    if rates:
        above = rates[-1][RATE]
        end = _find_end(above, RATE_TO_SUM, below.within(top=above.bottom))
    else:
        end = _find_end(names, HEADER_TO_SUM, below)
    return Totals(header, rates, *end) if end else None


def _is_rate_header(names: Text) -> bool:
    return do_end_at(names.cells, HEADER_ENDS)


def _find_rates(names: Text, lines: Lines) -> list[Cells]:
    rates: list[Cells] = []
    above, distance = names, HEADER_TO_RATE
    for line in lines:
        cells = split_columns(line, RATE_COLUMNS, RATE_ENDS)
        if cells is None or not follows(above, cells[RATE], distance):
            break
        rates.append(cells)
        above, distance = cells[RATE], RATE_LINE
    return rates


def _find_end(above: Text, distance: Distance, rest: Text) -> End | None:
    """Finds the row of the sum and the amount to pay below another line."""
    if not rest or not follows(above, rest, distance):
        return None
    row = rest.within(bottom=rest.top + SUM_HEIGHT)
    label = row.within(right=LABEL_RIGHT)
    sums = split_columns(row.leave_out(label), SUM_COLUMNS, SUM_ENDS)
    below = rest.leave_out(row)
    if sums is None or not below or not label:
        return None
    total_label, *others = below.lines[0].cells
    is_in_place = is_near(label.right, SUM_RIGHT) and is_near(total_label.left, TOTAL_LEFT)
    if len(others) != 1 or not is_in_place:
        return None
    total = others[0]
    money = parse_total(total.text)
    is_below = follows(sums[NET], total, SUM_TO_TOTAL)
    if money is None or not is_below or not is_text_to(total, TOTAL_RIGHT, TOTAL):
        return None
    return End(label, sums, total_label, total, money)
