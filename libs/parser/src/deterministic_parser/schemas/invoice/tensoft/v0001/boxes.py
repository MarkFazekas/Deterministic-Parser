"""Finds the parts of the two boxes at the top by the lines on which they stand.

The first two lines of a box are for the name, and the next three for the address, also if they stay empty. A longer
text needs more, and moves down what follows it. So a gap shows where a short name ends. After a long one there is none,
and only a line that had room for the next word does.
"""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.tensoft.v0001.check import BUYER_LEFT
from deterministic_parser.schemas.invoice.tensoft.v0001.frame import (
    BOLD,
    LEFT,
    LINE,
    SAME_DISTANCE,
    USUAL,
    goes_on,
    measure_step,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

    type Lines = Sequence[Text]
    type Numbered = Sequence["Place"]

SELLER_RIGHT = 297
BUYER_RIGHT = 566
WIDTH = 257
TO_NAME = 14.7
# The numbers of the first lines of the address and of the lines with a label.
ADDRESS = 2
NAME_LINES = (0, 1, ADDRESS)
FIELDS = 5
# With the colon, but not that of a web address.
LABEL = "^[^:0-9]+:(?!//)"


class Place(NamedTuple):
    """A line and its number, which counts from the first line of the name."""

    number: int
    line: Text


class Field(NamedTuple):
    """A label with a colon and its value, which can go on on the next lines."""

    label: Text
    parts: Lines


class Box(NamedTuple):
    """The lines of a box that stand where the next line of their kind does."""

    names: Lines
    address: Lines
    # The last bold line, if it has a label.
    tax: Text | None
    # Whether an empty line shows that it is no part of the address.
    is_tax_apart: bool
    # Those in the usual font.
    contacts: Sequence[Field]

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        if self.tax:
            yield split_field(self.tax).label
        yield from (field.label for field in self.contacts)


class Boxes(NamedTuple):
    """Both boxes. Their places tell which one is that of the seller."""

    labels: Sequence[Text]
    seller: Box
    buyer: Box


def find_boxes(labels: Sequence[Text], region: Text) -> Boxes:
    """Finds the parts of both boxes, given the two labels and all between them and the row of the dates."""
    seller, buyer = labels
    left_lines = region.take_column_lines(left=LEFT - 1, right=SELLER_RIGHT)
    right_lines = region.take_column_lines(left=BUYER_LEFT - 1, right=BUYER_RIGHT)
    return Boxes(
        labels=labels,
        seller=_find_box(seller, left_lines, LEFT),
        buyer=_find_box(buyer, right_lines, BUYER_LEFT),
    )


def split_field(line: Text) -> Field:
    """Splits a line behind its first colon.

    It needs no known label, because the labels tell the language only after they are found. That is why
    `document.split_label` does not fit. The form of the value tells whether there is more behind the label.
    """
    label = line.search(LABEL)
    if label is None:
        return Field(line, ())
    rest = line.leave_out(label)
    return Field(label, (rest,) if rest else ())


def _find_box(label: Text, lines: Lines, left: float) -> Box:
    numbered = _number_lines(label, lines)
    bold = _take(numbered, left, BOLD)
    others = _take(numbered[len(bold) :], left, USUAL)
    end = bold[-1].number + 1 if bold else 0
    contacts = _find_contacts(others, max(FIELDS, end))
    names = _find_names(bold)
    if names is None:
        return Box((), (), None, is_tax_apart=False, contacts=contacts)
    # At most two lines are for the name, so the address always starts at the same place.
    address, tax, is_tax_apart = _split_address(bold[len(names) :])
    return Box(names, address, tax, is_tax_apart, contacts)


def _number_lines(label: Text, lines: Lines) -> Numbered:
    """Numbers the lines by their distances, up to the first one that stands between two lines of the layout."""
    numbered: list[Place] = []
    above, number, offset = label, -1, TO_NAME - LINE
    for line in lines:
        distance = measure_step(above, line) - offset
        count = round(distance / LINE)
        difference = abs(distance - count * LINE)
        if count < 1 or difference > SAME_DISTANCE:
            break
        number += count
        numbered.append(Place(number, line))
        above, offset = line, 0
    return numbered


def _take(numbered: Numbered, left: float, size: float) -> Numbered:
    """Takes the first lines, as long as they start at the edge and have the size."""
    taken = takewhile(lambda place: starts_at(place.line, left, size), numbered)
    return list(taken)


def _find_names(bold: Numbered) -> Lines | None:
    """Finds the lines of the name, or nothing if it is not certain where it ends."""
    lines = dict(bold)
    first, second, third = map(lines.get, NAME_LINES)
    if second is None:
        return [first] if first else []
    # The second line stays empty below a short name, so what stands there then is something else.
    if first is None or not goes_on(first, second, WIDTH):
        return None
    # If the second line is full, the third one can be a part of the name or of the address.
    is_open = third is not None and goes_on(second, third, WIDTH)
    return None if is_open else [first, second]


def _split_address(rest: Numbered) -> tuple[Lines, Text | None, bool]:
    """Splits the address from the line of the tax number, and tells whether there is an empty line between them."""
    if not rest:
        return (), None, False
    *above, last = rest
    end = above[-1].number + 1 if above else ADDRESS
    is_in_place = last.number == max(FIELDS, end)
    if is_in_place and split_field(last.line).parts:
        return _find_address(above), last.line, last.number > end
    return _find_address(rest), None, False


def _find_address(rest: Numbered) -> Lines:
    """Takes the lines of the address, or none if there is a gap in it or a larger one above it."""
    together = _take_together(rest)
    # The first line stays empty if there is no city.
    if len(together) < len(rest) or not rest:
        return ()
    first = rest[0].number
    return () if first > ADDRESS + 1 else [place.line for place in rest]


def _take_together(places: Numbered) -> Numbered:
    """Takes the first lines, up to the first gap."""
    together = list(places[:1])
    for place in places[1:]:
        if place.number > together[-1].number + 1:
            break
        together.append(place)
    return together


def _find_contacts(places: Numbered, first: int) -> Sequence[Field]:
    """Finds the lines with a label below the address. A line without one goes on with the value above it."""
    contacts: list[Field] = []
    above: Text | None = None
    if places and places[0].number != first:
        return contacts
    for _, line in _take_together(places):
        if not _add_contact(contacts, above, line):
            break
        above = line
    return contacts


def _add_contact(contacts: list[Field], above: Text | None, line: Text) -> bool:
    if line.search(LABEL):
        contacts.append(split_field(line))
        return True
    if above is None or not goes_on(above, line, WIDTH):
        return False
    last = contacts.pop()
    parts = (*last.parts, line)
    contacts.append(Field(last.label, parts))
    return True
