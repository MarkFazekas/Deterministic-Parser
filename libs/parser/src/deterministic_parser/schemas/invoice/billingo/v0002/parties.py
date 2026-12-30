"""Reads the seller and the buyer, and states their measures in this design."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billingo.codes import BUYER_TAX_NUMBER
from deterministic_parser.schemas.invoice.billingo.entries import Field, RowStyle
from deterministic_parser.schemas.invoice.billingo.geometry import are_different
from deterministic_parser.schemas.invoice.billingo.parties import (
    ANY_CODE,
    PartyStyle,
    list_seller_fields,
    read_buyer,
    read_numbers,
    read_party,
)
from deterministic_parser.schemas.invoice.billingo.v0002 import labels
from deterministic_parser.schemas.invoice.billingo.v0002.frame import LEFT, SECOND_LEFT, TINY

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.billingo.parties import Party
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.invoice.billingo.v0002.frame import Design

NAME_SIZE = 14.4
HEADING_TO_NAME = 14.8
NAME_LINE = 16.8
NAME_TO_ADDRESS = 18.8
ADDRESS_TO_NUMBERS = 19.4
NUMBERS_TOLERANCE = 2
ROW = 12.4
ROW_TOLERANCE = 3
SELLER_WIDTH = 256.5
SELLER_FIELDS = list_seller_fields(labels.PARTY_LABELS, labels.SEPARATE_LABELS)
BUYER_WIDTH = 241.9
BUYER_FIELDS = (Field("buyer_tax_number", labels.TAX_NUMBER, ANY_CODE, BUYER_TAX_NUMBER),)


def measure_parties(design: Design) -> PartyStyle:
    """Returns the measures, some of which depend on the letters."""
    return PartyStyle(
        lefts=(LEFT, SECOND_LEFT),
        name_size=NAME_SIZE,
        heading_to_name=HEADING_TO_NAME,
        name_line=NAME_LINE,
        name_to_address=NAME_TO_ADDRESS,
        address_size=design.address_size,
        address_line=design.address_line,
        address_to_numbers=ADDRESS_TO_NUMBERS,
        numbers_tolerance=NUMBERS_TOLERANCE,
        rows=RowStyle(TINY, design.value_size, ROW, ROW_TOLERANCE),
    )


def read_parties(reader: Reader, seller: Party, buyer: Party) -> None:
    """Reads both, as far as they are certain."""
    if not are_different((seller.heading, buyer.heading)):
        return
    read_party(reader, "seller", seller, labels.SELLER, labels.CLEAR_LABELS)
    read_numbers(reader, seller, SELLER_FIELDS, SELLER_WIDTH)
    if read_buyer(reader, buyer, labels.BUYER, labels.CLEAR_LABELS):
        read_numbers(reader, buyer, BUYER_FIELDS, BUYER_WIDTH)
