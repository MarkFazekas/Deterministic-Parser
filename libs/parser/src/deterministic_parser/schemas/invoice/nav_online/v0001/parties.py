"""Reads the seller and the buyer, who stand side by side: a name with an address, and labelled numbers below it."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.nav_online.v0001.claims import split_field
from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    BUYER_FIELD,
    BUYER_LEFT,
    FIELD,
    LEFT,
    NEXT_LINE,
    NEXT_ROW,
    follows,
    is_left,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import (
    BANK_ACCOUNT,
    BUYER,
    CLEAR_LABELS,
    REGISTRATION,
    SELLER,
    SELLER_NOTE,
    STATUS,
    TAX_NUMBER,
    VAT_NUMBER,
    has_label,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.party_numbers import find_rows, read_numbers

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims, Field

# Between the columns.
MIDDLE = 352

SELLER_NUMBERS: Mapping[Label, str] = MappingProxyType(
    {
        TAX_NUMBER: "seller_tax_number",
        REGISTRATION: "seller_registration_number",
        VAT_NUMBER: "seller_vat_number",
        BANK_ACCOUNT: "bank_account",
    }
)
BUYER_NUMBERS: Mapping[Label, str] = MappingProxyType({TAX_NUMBER: "buyer_tax_number"})


class Party(NamedTuple):
    """The parts of a column."""

    label: Text
    # The name behind the label, and the lines below it.
    block: Sequence[Text]
    numbers: Sequence[Field]
    # What the seller is. The buyer has no such line.
    status: Text | None

    def list_labels(self) -> Iterator[Text]:
        """Lists the labels."""
        yield self.label
        for number in self.numbers:
            yield number.label


def find_seller(region: Text) -> Party | None:
    """Finds the parts of the left column."""
    return _find_party(region.take_column(right=MIDDLE).lines, LEFT, FIELD)


def find_buyer(region: Text) -> Party | None:
    """Finds the parts of the right column."""
    return _find_party(region.take_column(left=MIDDLE).lines, BUYER_LEFT, BUYER_FIELD)


def read_seller(claims: Claims, seller: Party) -> None:
    """Reads the left column. The place tells that it is the seller."""
    _read_block(claims, seller, SELLER, "seller")
    read_numbers(claims, seller.numbers, SELLER_NUMBERS)
    status = seller.status
    if status and not status.search("[0-9:]") and not has_label(status):
        claims.document.data.read("seller_note", status)
        if not SELLER_NOTE.is_known(status.text):
            message = f'"{status.text}" is not a known note about the seller. It may contradict the invoice.'
            claims.document.warn("unknown_message", message, status)


def read_buyer(claims: Claims, buyer: Party) -> None:
    """Reads the right column."""
    _read_block(claims, buyer, BUYER, "buyer")
    read_numbers(claims, buyer.numbers, BUYER_NUMBERS)


def _find_party(lines: Sequence[Text], left: float, field_left: float) -> Party | None:
    block = _take_block(lines, left)
    first = split_field(block[0]) if block else None
    if first is None:
        return None
    last_line = block[-1]
    numbers: list[Field] = []
    for row in find_rows(last_line, lines[len(block) :], field_left):
        numbers += row.numbers
        last_line = row.last_line
    status = _find_status(last_line, lines, left)
    # The name can be missing.
    names = (first.rest, *block[1:])
    return Party(first.label, list(filter(None, names)), numbers, status)


def _find_status(above: Text, lines: Sequence[Text], left: float) -> Text | None:
    for line in lines:
        if is_left(line, left) and follows(above, line, NEXT_ROW):
            return line
    return None


def _take_block(lines: Sequence[Text], left: float) -> Sequence[Text]:
    """Takes the lines from the first one on that follow each other as those of one text."""
    block: list[Text] = []
    for line in lines:
        if block and not follows(block[-1], line, NEXT_LINE):
            break
        if not is_left(line, left):
            break
        block.append(line)
    return block


def _read_block(claims: Claims, party: Party, label: Label, name: str) -> None:
    """Reads the name with the address. The label is printed even if there is no name."""
    is_read = not party.block
    if party.block:
        is_read = read_free_text(claims.document, name, party.block, clear=CLEAR_LABELS)
        STATUS.warn_about_lines(claims.document, party.block)
    if is_read:
        claims.label(party.label, label)
