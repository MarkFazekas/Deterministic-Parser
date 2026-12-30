"""Reads the seller and the buyer, and states their measures in this design."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.entries import RowStyle
from deterministic_parser.schemas.invoice.billingo.geometry import are_different
from deterministic_parser.schemas.invoice.billingo.parties import (
    PartyStyle,
    list_seller_fields,
    read_buyer,
    read_numbers,
    read_party,
)
from deterministic_parser.schemas.invoice.billingo.v0003 import labels
from deterministic_parser.schemas.invoice.billingo.v0003.frame import LEFT, LINE, SECOND_LEFT, TINY, USUAL

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.billingo.parties import Party
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

NAME_SIZE = 12
HEADING_TO_NAME = 12.5
NAME_LINE = 14.2
NAME_TO_ADDRESS = 16.1
ADDRESS_TO_NUMBERS = 17.8
NUMBERS_TOLERANCE = 1.1
ROW = 12.4
ROW_TOLERANCE = 2.5
STYLE = PartyStyle(
    lefts=(LEFT, SECOND_LEFT),
    name_size=NAME_SIZE,
    heading_to_name=HEADING_TO_NAME,
    name_line=NAME_LINE,
    name_to_address=NAME_TO_ADDRESS,
    address_size=USUAL,
    address_line=LINE,
    address_to_numbers=ADDRESS_TO_NUMBERS,
    numbers_tolerance=NUMBERS_TOLERANCE,
    rows=RowStyle(TINY, USUAL, ROW, ROW_TOLERANCE),
)
SELLER_WIDTH = 256
SELLER_FIELDS = list_seller_fields(labels.PARTY_LABELS, labels.SEPARATE_LABELS)


def read_parties(reader: Reader, seller: Party, buyer: Party) -> None:
    """Reads both, as far as they are certain."""
    if not are_different((seller.heading, buyer.heading)):
        return
    read_party(reader, "seller", seller, labels.SELLER, labels.CLEAR_LABELS)
    read_numbers(reader, seller, SELLER_FIELDS, SELLER_WIDTH)
    read_buyer(reader, buyer, labels.BUYER, labels.CLEAR_LABELS)
