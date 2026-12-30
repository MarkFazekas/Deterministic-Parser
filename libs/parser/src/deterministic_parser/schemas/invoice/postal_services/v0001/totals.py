"""Finds the totals below the items: a row for each rate, their total and the grand total."""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    CORNER_RIGHT,
    HEAD,
    LEFT,
    ROW,
    follows,
    is_run,
    make_columns,
    split_row,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.headers import Header, split_header
from deterministic_parser.schemas.invoice.postal_services.v0001.values import parse_number, parse_rate

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.frame import Cells

NAME = "rate"
BASE = "vat_base"
VAT = "vat"
COLUMNS = make_columns(
    left={NAME: LEFT},
    right={
        "net": 216,
        "discount": 280.8,
        "surcharge": 345.6,
        BASE: 417.6,
        VAT: 482.4,
        "gross": 554.4,
    },
)
AMOUNT_COLUMNS = tuple(name for name in COLUMNS if name != NAME)
GRAND = make_columns({NAME: LEFT}, {"total": CORNER_RIGHT})
# The headers of the tax base and the VAT can touch.
FEWEST_HEADERS = len(COLUMNS) - 1
# From the last line of the items, and from the rule if there is none.
TO_HEADER = 26
FROM_RULE = 27.7
# From the total to the grand total.
TO_GRAND_TOTAL = 24.7


class Totals(NamedTuple):
    """The texts of the totals. The rows are empty and the others are missing if they are not as they should be."""

    header: Header
    rates: Sequence[Cells]
    total: Cells
    grand_total: Cells
    # The lines below the totals.
    rest: Sequence[Text]


def find_start(lines: Sequence[Text]) -> int | None:
    """Finds the header of the totals among the lines below the header of the items."""
    for index, line in enumerate(lines):
        cells = split_header(line, COLUMNS)
        if len(cells) >= FEWEST_HEADERS and NAME in cells:
            return index
    return None


def find_totals(before: Text, lines: Sequence[Text]) -> Totals:
    """Reads the lines from the header on. The line before it is the last one of the items, or the rule."""
    header, *rows = lines
    cells = [split_row(line, COLUMNS) for line in rows]
    rates = list(takewhile(_is_rate, cells))
    total, end = _find_ends(rows[len(rates) :])
    names = Header((header,), split_header(header, COLUMNS))
    count = len(rates) + 2
    if not end or not _is_even(before, header, rows[:count]):
        return Totals(names, (), {}, {}, rows)
    return Totals(names, rates, total, end, rows[count:])


def _find_ends(rows: Sequence[Text]) -> tuple[Cells, Cells]:
    """Finds the total and the grand total in the first two lines below the rates."""
    if len(rows) < 2:  # noqa: PLR2004 -- see above
        return {}, {}
    total = split_row(rows[0], COLUMNS)
    grand_total = split_row(rows[1], GRAND, HEAD)
    if not _has_amounts(total) or total[NAME].search("[0-9]"):
        return {}, {}
    if grand_total.keys() != GRAND.keys():
        return {}, {}
    return (total, grand_total) if _is_number(grand_total["total"]) else ({}, {})


def _is_rate(cells: Cells) -> bool:
    return _has_amounts(cells) and parse_rate(cells[NAME].text) is not None


def _has_amounts(cells: Cells) -> bool:
    """Tells whether all columns have a text, and each but the first one a number."""
    is_whole = cells.keys() == COLUMNS.keys()
    return is_whole and all(_is_number(cells[name]) for name in AMOUNT_COLUMNS)


def _is_number(text: Text) -> bool:
    return parse_number(text.text) is not None


def _is_even(before: Text, header: Text, rows: Sequence[Text]) -> bool:
    """Tells whether all lines follow each other. Only the whole block moves to the next page."""
    is_below = follows(before, header, TO_HEADER) or follows(before, header, FROM_RULE)
    is_moved = header.page == before.page + 1
    *others, last = rows
    is_table = is_run([header, *others], ROW)
    is_end = follows(others[-1], last, TO_GRAND_TOTAL)
    return is_table and is_end and (is_below or is_moved)
