"""Finds the items. Each has a line for the article, one for the amounts, and a third one if its price is for several units.

The lines are told by their columns, and the lines of an item must follow each other in this order.
"""

import re
from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    HEAD,
    LEFT,
    ROW,
    TABLE,
    WRAPPED_ROW,
    follows,
    is_near,
    make_columns,
    split_row,
    starts_at,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.headers import Header, is_same, split_header
from deterministic_parser.schemas.invoice.postal_services.v0001.values import parse_number, parse_rate

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.frame import Cells
    from deterministic_parser.schemas.invoice.postal_services.v0001.pages import Frame

# The line below the header is a text too. Nothing else can be in it, because each of its letters is the same.
RULE = "_+"
RULE_RIGHT = 553.1
HEADER_LINES = 3
# From the last line of the header to the rule, and from the rule to the first item.
TO_RULE = 12.6
FROM_RULE = 16

TARIFF = "tariff_number"
RATE = "vat_rate"
UNIT = "unit"
FIRST_COLUMNS = make_columns(
    left={TARIFF: LEFT, "article_number": 115.2, "description": 201.6},
    right={RATE: 482.4},
)
SECOND_COLUMNS = make_columns(
    left={UNIT: LEFT},
    right={
        "quantity": 86.4,
        "unit_price": 158.4,
        "net": 230.4,
        "discount": 288,
        "surcharge": 345.6,
        "vat_base": 417.6,
        "vat": 482.4,
        "gross": 554.4,
    },
)
NUMBERS = tuple(name for name in SECOND_COLUMNS if name != UNIT)
# Such as "EUR/1.000 PC". The unit can be missing.
PRICE_LEFT = 113.6
PRICE = "^[A-Z]{3}/[1-9][0-9.]*(?: .+)?$"

# Each line of the table becomes a letter: the first line of an item, more of its texts, its amounts, more of its unit,
# and the line about the price. No document has a tariff number, so nobody knows its form, and a line with one is unknown.
FIRST = "f"
MORE = "m"
AMOUNTS = "a"
MORE_UNIT = "u"
PER = "p"
UNKNOWN = "?"
ITEM = re.compile("fm*au*p?")
DISTANCES: Mapping[str, float] = MappingProxyType(
    {FIRST: ROW, MORE: WRAPPED_ROW, AMOUNTS: ROW, MORE_UNIT: WRAPPED_ROW, PER: ROW}
)


class Line(NamedTuple):
    """A line of the table, with its letter and its cells."""

    text: Text
    kind: str
    cells: Cells


class RawItem(NamedTuple):
    """The texts of an item."""

    # Those of the article, each with all its lines.
    article: Sequence[Text]
    description: Sequence[Text]
    rate: Text
    unit: Sequence[Text]
    numbers: Cells
    price_line: Text | None


class ItemTable(NamedTuple):
    """The header of the items, and what stands below it up to the end of the document."""

    header: Header
    second_header: Header
    rules: Sequence[Text]
    lines: Sequence[Text]


class RawItems(NamedTuple):
    """The items, and whether they are all that stands in the table. Otherwise, their sum says nothing."""

    rows: Sequence[RawItem]
    are_all: bool


def find_table(frames: Sequence[Frame]) -> ItemTable | None:
    """Finds the header of the items by the rule below it, and the lines after it without the repeated headers."""
    for index, frame in enumerate(frames):
        place = next(filter(is_rule, frame.lines), None)
        if place is not None:
            count = frame.lines.index(place) + 1
            header = frame.lines[max(count - HEADER_LINES, 0) : count]
            if not _is_header(header):
                return None
            others = frames[index + 1 :]
            return _make_table(header, frame.lines[count:], others)
    return None


def _is_header(lines: Sequence[Text]) -> bool:
    """Tells whether there are two lines with the texts of the columns above the rule."""
    if len(lines) < HEADER_LINES:
        return False
    first, second, rule = lines
    if not split_header(first, FIRST_COLUMNS) or not split_header(second, SECOND_COLUMNS):
        return False
    return follows(first, second, ROW) and follows(second, rule, TO_RULE)


def is_rule(line: Text) -> bool:
    """Tells whether a line is the one that is made of letters: only underscores, from edge to edge."""
    is_whole = starts_at(line, LEFT, HEAD) and is_near(line.right, RULE_RIGHT)
    return is_whole and re.fullmatch(RULE, line.text) is not None


def _make_table(header: Sequence[Text], rest: Sequence[Text], others: Sequence[Frame]) -> ItemTable:
    first, second, rule = header
    lines = list(rest)
    repeated: list[Text] = []
    for frame in others:
        count = HEADER_LINES if is_same(frame.lines, header) else 0
        repeated += frame.lines[:count]
        lines += frame.lines[count:]
    first_cells = split_header(first, FIRST_COLUMNS)
    second_cells = split_header(second, SECOND_COLUMNS)
    return ItemTable(
        Header((first,), first_cells, repeated[::HEADER_LINES]),
        Header((second,), second_cells, repeated[1::HEADER_LINES]),
        [rule, *repeated[HEADER_LINES - 1 :: HEADER_LINES]],
        lines,
    )


def find_items(table: ItemTable, count: int) -> RawItems:
    """Finds the items in the first lines of the table."""
    lines = [_classify(line) for line in table.lines[:count]]
    letters = "".join(line.kind for line in lines)
    places = [match.span() for match in ITEM.finditer(letters)]
    groups = [lines[start:end] for start, end in places]
    if not _are_even(table.rules[0], lines):
        return RawItems((), are_all=False)
    are_all = sum(map(len, groups)) == len(lines)
    return RawItems(list(map(_make_item, groups)), are_all)


def _classify(line: Text) -> Line:
    first = split_row(line, FIRST_COLUMNS)
    if first and TARIFF not in first:
        return Line(line, _classify_article(first), first)
    second = split_row(line, SECOND_COLUMNS)
    if second.keys() == {UNIT}:
        return Line(line, MORE_UNIT, second)
    if second.keys() >= set(NUMBERS):
        numbers = [parse_number(second[name].text) for name in NUMBERS]
        return Line(line, UNKNOWN if None in numbers else AMOUNTS, second)
    is_price = starts_at(line, PRICE_LEFT, TABLE) and line.search(PRICE)
    return Line(line, PER if is_price else UNKNOWN, {})


def _classify_article(cells: Cells) -> str:
    """Tells the first line of an item by its rate. The next ones have more of the texts."""
    rate = cells.get(RATE)
    if rate is None:
        return MORE
    return UNKNOWN if parse_rate(rate.text) is None else FIRST


def _can_follow(before: Line, after: Line) -> bool:
    if UNKNOWN in {before.kind, after.kind}:
        return True
    if after.text.page == before.text.page + 1:
        return after.kind in {FIRST, AMOUNTS, PER}
    return follows(before.text, after.text, DISTANCES[after.kind])


def _are_even(rule: Text, lines: Sequence[Line]) -> bool:
    """Tells whether no line is missing between two others. A line that nobody understands is a leftover anyway."""
    if not lines or lines[0].kind == UNKNOWN:
        return True
    joints = [_can_follow(before, after) for before, after in pairwise(lines)]
    return follows(rule, lines[0].text, FROM_RULE) and all(joints)


def _make_item(group: Sequence[Line]) -> RawItem:
    article = [line.cells for line in group if line.kind in {FIRST, MORE}]
    amounts = next(line.cells for line in group if line.kind == AMOUNTS)
    more = [line.cells[UNIT] for line in group if line.kind == MORE_UNIT]
    unit = amounts.get(UNIT)
    prices = [line.text for line in group if line.kind == PER]
    return RawItem(
        article=list(_list_cells(article, "article_number")),
        description=list(_list_cells(article, "description")),
        rate=group[0].cells[RATE],
        unit=[unit, *more] if unit else [],
        numbers={name: amounts[name] for name in NUMBERS},
        price_line=prices[0] if prices else None,
    )


def _list_cells(lines: Sequence[Cells], name: str) -> Iterator[Text]:
    yield from filter(None, (cells.get(name) for cells in lines))
