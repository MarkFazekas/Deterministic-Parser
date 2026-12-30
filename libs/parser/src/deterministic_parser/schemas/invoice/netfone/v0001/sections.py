"""Puts the rows of the table together: which contract, phone number and group each item belongs to.

A contract and a phone number are printed once, above their items, and again in their subtotals. Only if both have the
same number, an item gets it. So a heading or a subtotal that is missing never gives an item the number of another one.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.netfone.v0001 import rows as kinds
from deterministic_parser.schemas.invoice.netfone.v0001.parties import split_field
from deterministic_parser.schemas.invoice.netfone.v0001.values import parse_code, parse_phone

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.netfone.v0001.rows import Row

NUMBER = r"\S*[0-9]\S*"


class Heading(NamedTuple):
    """The label of a contract or a phone number, its number, and the name of the contract."""

    label: Text
    number: Text
    name: Text | None = None


class Subtotal(NamedTuple):
    """The row with the subtotals: the label of the contract, the number, the word behind it and the amounts."""

    label: Text | None
    number: Text
    word: Text
    amounts: Sequence[Text]


@dataclass(slots=True)
class Section:
    """A contract or a phone number. It is proved if its subtotal repeats its number."""

    heading: Heading
    contract: Section | None = None
    subtotal: Subtotal | None = None


class PlacedItem(NamedTuple):
    """An item, and where it belongs."""

    row: Row
    contract: Section
    phone: Section | None = None
    group: Text | None = None

    def is_in(self, section: Section) -> bool:
        """Tells whether the item belongs to a contract or a phone number."""
        return section is self.contract or section is self.phone


class Table(NamedTuple):
    """What all rows of the table say. A row that is at a wrong place is left out."""

    contracts: Sequence[Section]
    phones: Sequence[Section]
    items: Sequence[PlacedItem]
    # Whether every row has its place, so that the sums can be compared.
    is_whole: bool

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        for section in (*self.contracts, *self.phones):
            yield section.heading.label
            if section.subtotal:
                yield section.subtotal.word


class _Builder:
    """Goes through the rows, and knows the contract, the phone number and the group that are open."""

    def __init__(self) -> None:
        self.contracts: list[Section] = []
        self.phones: list[Section] = []
        self.items: list[PlacedItem] = []
        self.contract: Section | None = None
        self.phone: Section | None = None
        self.group: Text | None = None

    def add(self, row: Row | None) -> bool:
        """Adds a row, and tells whether it has a place."""
        if row is None:
            # It can be the name of another group, so the next items have none.
            self.group = None
            return False
        if row.kind in kinds.HEADINGS:
            return self._open(row)
        if row.kind in kinds.SUMS:
            return self._close(row)
        return self._add_item(row)

    def _open(self, row: Row) -> bool:
        if row.kind == kinds.GROUP:
            return self._open_group(row.name)
        # The subtotal of the phone number above is missing if that is still open.
        is_closed = self.phone is None
        self.phone = None
        self.group = None
        if row.kind == kinds.PHONE:
            return self._open_phone(row) and is_closed
        is_closed = is_closed and self.contract is None
        heading = _split_contract(row.name)
        self.contract = Section(heading) if heading else None
        self.contracts += [self.contract] if self.contract else []
        return is_closed and heading is not None

    def _open_group(self, name: Text) -> bool:
        self.group = name if self.phone else None
        return self.group is not None

    def _open_phone(self, row: Row) -> bool:
        printed = split_field(row.name)
        if printed is None or self.contract is None:
            return False
        if parse_phone(printed.rest.text) is None:
            return False
        self.phone = Section(Heading(printed.label, printed.rest), self.contract)
        self.phones.append(self.phone)
        return True

    def _close(self, row: Row) -> bool:
        section = self.phone
        if row.kind == kinds.CONTRACT_SUM:
            # The subtotal of the phone number is missing if that is still open.
            section = None if self.phone else self.contract
            self.contract = None
        self.phone = None
        self.group = None
        subtotal = _split_subtotal(row, section.heading) if section else None
        if section is None or subtotal is None:
            return False
        section.subtotal = subtotal
        return True

    def _add_item(self, row: Row) -> bool:
        is_direct = row.kind == kinds.CONTRACT_ITEM
        has_place = is_direct == (self.phone is None)
        if self.contract is None or not has_place:
            return False
        item = PlacedItem(row, self.contract, self.phone, self.group)
        self.items.append(item)
        return True


def build_table(rows: Iterable[Row | None]) -> Table:
    """Puts the rows of all pages together."""
    builder = _Builder()
    are_placed = list(map(builder.add, rows))
    sections = (*builder.contracts, *builder.phones)
    is_whole = all(are_placed) and all(section.subtotal for section in sections)
    return Table(builder.contracts, builder.phones, builder.items, is_whole)


def _split_contract(printed: Text) -> Heading | None:
    """Splits "Contract LF-208 Museum desk" at the first word with a digit."""
    number = printed.search(NUMBER)
    label = printed.within(right=number.left) if number else None
    if not number or not label or parse_code(number.text) is None:
        return None
    return Heading(label, number, printed.within(left=number.right))


def _split_subtotal(row: Row, heading: Heading) -> Subtotal | None:
    """Splits "Contract LF-208 total" and "000000208 total", if the number is that of the heading."""
    printed = row.name
    number = printed.find_words(heading.number.text)
    if number is None:
        return None
    label = printed.within(right=number.left)
    word = printed.within(left=number.right)
    expected = "" if row.kind == kinds.PHONE_SUM else heading.label.text
    if label.text != expected or not word or word.search("[0-9:]"):
        return None
    return Subtotal(label or None, number, word, row.cells)
