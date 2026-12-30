"""Finds the names, the addresses and the numbers of the seller, the buyer and the delivery address."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.claims import Labelled, split_label
from deterministic_parser.schemas.invoice.libristo.v0001.frame import (
    LEFT,
    SMALL,
    is_at_height,
    is_between,
    is_text,
    split_at,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Text

    type Lines = Sequence[Text]
    type Limits = tuple[float, float]

SELLER_NUMBERS = 171.1
# Before the dates.
SELLER_RIGHT = 440
BUYER_LEFT = 45.5
# The width of these columns depends on their texts.
BUYER_NUMBERS = (120, 156)
DELIVERY = (210, 240)
# Behind the delivery address and before the advertisement.
PARTIES_RIGHT = 420

# From the top of one line to the top of the next.
NEXT_LINE = (7.2, 8.7)
TO_REGISTRATION = (9, 11)
NEXT_SMALL_LINE = (5.6, 6.8)


class Party(NamedTuple):
    """The seller or the buyer."""

    label: Text
    # The name and the address.
    lines: Lines
    # The company number and the tax number, of which one that is empty has only its label.
    numbers: Sequence[Labelled]


class Seller(NamedTuple):
    """The seller, and the small lines about its registration."""

    party: Party
    registration: Lines


class Buyer(NamedTuple):
    """The buyer and the delivery address beside it. Without the middle column, only the labels are found."""

    label: Text
    delivery_label: Text
    party: Party | None = None
    delivery: Lines = ()


def find_seller(upper: Text, label: Text, end: float) -> Seller:
    """Finds the columns below the label of the seller."""
    below = upper.within(top=label.bottom, bottom=end)
    names, numbers = _split_columns(below.take_column(right=SELLER_RIGHT), SELLER_NUMBERS)
    fields = _take(numbers, label, SELLER_NUMBERS)
    party = Party(label, _take_address(names, label, LEFT), _find_numbers(fields))
    return Seller(party, _find_registration(numbers, fields))


def find_buyer(upper: Text, seller_top: float) -> Buyer | None:
    """Finds the only line that starts with the label of the buyer and has another label beside it."""
    for label in upper.within(top=seller_top).cells:
        delivery = _find_delivery(upper.cells, label) if starts_at(label, BUYER_LEFT) else None
        if delivery:
            return _find_buyer_columns(upper, label, delivery)
    return None


def _find_delivery(cells: Iterable[Text], label: Text) -> Text | None:
    for cell in cells:
        is_beside = is_between(cell.left, DELIVERY) and is_at_height(cell, label.top)
        if is_beside and is_text(cell):
            return cell
    return None


def _find_buyer_columns(upper: Text, label: Text, delivery: Text) -> Buyer:
    """Finds the three columns below the labels, whose places the labels of the first two lines tell."""
    below = upper.within(top=label.bottom).take_column(right=PARTIES_RIGHT)
    left = _find_numbers_left(below, delivery.left)
    if left is None:
        return Buyer(label, delivery)
    names, numbers, addresses = _split_columns(below, left, delivery.left)
    fields = _find_numbers(_take(numbers, label, left))
    party = Party(label, _take_address(names, label, BUYER_LEFT), fields)
    return Buyer(label, delivery, party, _take_address(addresses, label, delivery.left))


def _find_numbers_left(below: Text, right: float) -> float | None:
    for line in below.lines[:1]:
        for cell in line.within(right=right).cells:
            if is_between(cell.left, BUYER_NUMBERS) and split_label(cell):
                return cell.left
    return None


def _split_columns(region: Text, *edges: float) -> Iterator[Lines]:
    """Splits each line at the left edges of the columns, and returns the lines of each column."""
    rows = [_split_line(line, edges) for line in region.lines]
    for place in range(len(edges) + 1):
        yield list(filter(None, (row[place] for row in rows)))


def _split_line(line: Text, edges: Sequence[float]) -> Lines:
    parts: list[Text] = []
    for edge in reversed(edges):
        line, part = split_at(line, edge)
        parts.append(part)
    return line, *reversed(parts)


def _take(lines: Lines, above: Text, left: float) -> Lines:
    """Takes the lines of one text, up to the first one that does not follow the line above it."""
    taken: list[Text] = []
    for line in lines:
        if starts_at(line, left) and _follows(above, line, NEXT_LINE):
            taken.append(line)
            above = line
    return taken


def _take_address(lines: Lines, above: Text, left: float) -> Lines:
    """Takes the lines of a name and an address, whose last one is a country. What follows it is something else.

    A line above the country can have two capitals too, such as the "KG" of a company with a long name.
    """
    taken = _take(lines, above, left)
    countries = list(filter(is_country, taken[1:]))
    if not countries:
        return taken
    end = countries[-1].top
    return [line for line in taken if line.top <= end]


def is_country(line: Text) -> bool:
    """Tells whether this is the code of a country with two letters."""
    return line.search("^[A-Z]{2}$") is not None


def _follows(above: Text, line: Text, distances: Limits) -> bool:
    return is_between(line.top - above.top, distances)


def _find_numbers(lines: Lines) -> Sequence[Labelled]:
    """Finds the labels, whose values stand behind them or below them.

    A label below another one is no value, so one that is empty takes nothing from its neighbour. Neither is a value
    read that has another line below it, because nobody can tell whether it goes on there.
    """
    fields: list[Labelled] = []
    below: list[Lines] = []
    for line in lines:
        field = split_label(line)
        if field:
            fields.append(field)
            below.append(())
        elif fields:
            below.append((*below.pop(), line))
    return [_find_value(*pair) for pair in zip(fields, below, strict=True)]


def _find_value(field: Labelled, below: Lines) -> Labelled:
    printed = [text for text in (field.rest, *below) if text]
    if len(printed) == 1:
        return field._replace(rest=printed[0])
    return field._replace(rest=field.label.pick(()))


def _find_registration(lines: Lines, fields: Lines) -> Lines:
    """Finds the small lines below the numbers of the seller."""
    small = [line for line in lines if starts_at(line, SELLER_NUMBERS, SMALL)]
    if not small or not fields:
        return ()
    are_close = [_follows(*pair, NEXT_SMALL_LINE) for pair in pairwise(small)]
    is_below = _follows(fields[-1], small[0], TO_REGISTRATION)
    return small if is_below and all(are_close) else ()
