"""Tells the items from the last rows of the table, which are the shipping, the discount and the rounding."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.find_table import ITEM_OFFSETS, SAME_OFFSET
from deterministic_parser.schemas.invoice.libristo.v0001.labels import DISCOUNT, ROUNDING, SHIPPING

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.libristo.v0001.find_table import Row

    type PrintedRows = Sequence[Row]

# In the order in which the layout prints them. The picture of the discount is wider than those of the others.
LAST_ROWS = (SHIPPING, DISCOUNT, ROUNDING)
OFFSETS = (12.8, 14, 12.8)
# What the rows are, by the places at which a wide picture says that this is the discount.
PATTERNS: Mapping[tuple[bool, ...], Sequence[Label]] = MappingProxyType(
    {
        (True,): (DISCOUNT,),
        (True, False): (DISCOUNT, ROUNDING),
        (False,): (SHIPPING,),
        (False, True): (SHIPPING, DISCOUNT),
        (False, False): (SHIPPING, ROUNDING),
        (False, True, False): LAST_ROWS,
    }
)
# Between the label of the shipping and the name of the carrier.
DASH = "(?<= )-(?= )"


class LastRow(NamedTuple):
    """A row whose label says what its amount is."""

    row: Row
    label: Label
    printed: Text
    dash: Text | None = None
    carrier: Text | None = None


class SortedRows(NamedTuple):
    """All rows, sorted."""

    items: Sequence[Row]
    last_rows: Sequence[LastRow]
    # Whether a row is in none of them.
    has_unread_row: bool


def sort_rows(rows: Sequence[Row], *, is_foreign: bool) -> SortedRows:
    """Sorts the rows by the wide space above the last ones.

    At the top of a page there is no such space. A row there is one of the last ones if its label says so, or in an
    unknown language if only this row has no code.
    """
    items, others = _split_rows(rows, is_foreign=is_foreign)
    items = list(filter(_is_item, items))
    last_rows = _name_by_place(others) if is_foreign else _name_by_label(others)
    count = len(items) + len(last_rows)
    return SortedRows(items, last_rows, has_unread_row=count != len(rows))


def _split_rows(rows: PrintedRows, *, is_foreign: bool) -> tuple[PrintedRows, PrintedRows]:
    items: list[Row] = []
    for row in rows:
        if _starts_last_rows(items, row, is_foreign=is_foreign):
            break
        items.append(row)
    count = len(items)
    return items, rows[count:]


def _starts_last_rows(above: Sequence[Row], row: Row, *, is_foreign: bool) -> bool:
    """Tells whether a row is the first one that is no item."""
    if row.is_apart:
        return True
    if not above or not row.is_first or row.code:
        return False
    if is_foreign:
        return all(other.code for other in above)
    return _find_known(row) is not None


def _is_item(row: Row) -> bool:
    """Tells whether a row can be an item. One with the label of a last row is none, unless it has a code."""
    return _has_offset(row, ITEM_OFFSETS) and _find_known(row) is None


def _name_by_label(rows: Sequence[Row]) -> Sequence[LastRow]:
    named = list(filter(None, map(_find_known, rows)))
    places = [LAST_ROWS.index(row.label) for row in named]
    return named if places == sorted(set(places)) else ()


def _find_known(row: Row) -> LastRow | None:
    for label, offset in zip(LAST_ROWS, OFFSETS, strict=True):
        found = _split(row, label)
        if found and _has_offset(row, (offset,)):
            is_known = label.is_known(found.printed.text)
            if is_known:
                return found
    return None


def _name_by_place(rows: Sequence[Row]) -> Sequence[LastRow]:
    """Names the rows by their order around the discount, or by the name of a carrier."""
    wide_offset = (OFFSETS[1],)
    are_discounts = tuple(_has_offset(row, wide_offset) for row in rows)
    labels = PATTERNS.get(are_discounts, ())
    if not labels:
        return ()
    dash = rows[0].names[0].search(DASH)
    if bool(dash) != (SHIPPING in labels):
        return ()
    found = map(_split, rows, labels, strict=True)
    return list(filter(None, found))


def _split(row: Row, label: Label) -> LastRow | None:
    """Splits the only line of a row. Only the shipping has something behind its label."""
    line, *others = row.names
    if others or row.code:
        return None
    dash = line.search(DASH) if label == SHIPPING else None
    if dash is None:
        return LastRow(row, label, line)
    carrier = line.search(f"{DASH} (.+)$")
    printed = line.search(f"^.+?(?= {DASH})")
    if carrier is None or printed is None:
        return None
    return LastRow(row, label, printed, dash, carrier.leave_out(dash))


def _has_offset(row: Row, offsets: Sequence[float]) -> bool:
    distances = [abs(row.offset - offset) for offset in offsets]
    return min(distances) <= SAME_OFFSET
