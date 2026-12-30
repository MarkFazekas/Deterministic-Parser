"""Reads the buyer at the right: the name, the address, and the numbers and contacts at their places below it."""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import codes, labels
from deterministic_parser.schemas.invoice.alza.v0001.frame import (
    LINE,
    SAME_SIZE,
    USUAL,
    WIDE,
    are_following,
    are_texts_from,
    are_wrapped,
    follows,
    is_near,
    is_text_from,
)
from deterministic_parser.schemas.invoice.alza.v0001.reader import Field, split_entry

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Entry, Reader

    # The left edge, and how far the row stands below the one of the kind.
    type Place = tuple[float, float]

BUYER_LEFT = 305.1
CITY_LEFT = 358.9
# How far the name starts below the row of the kind at least, and the width of a line.
BLOCK_TOP = 14
WIDTH = 271.5
NAME_TO_ADDRESS = (15.5, 16.8)
ADDRESS_LINE = (14.3, 15.7)
TAX_LEFT = 448.8
VAT_LEFT = 449.6
HIGHEST = 98
# A long name or address moves the rows below it: the first one stands at this distance below the city.
CITY_TO_ROWS = 17.3
NUMBER = codes.convert(codes.NUMBER)
PHONE_NUMBER = codes.convert(codes.PHONE)
REGISTRATION = Field("buyer_registration_number", labels.BUYER_REGISTRATION, NUMBER, codes.USUAL_REGISTRATION)
TAX = Field("buyer_tax_number", labels.BUYER_TAX, NUMBER, codes.USUAL_TAX)
VAT = Field("buyer_vat_number", labels.BUYER_VAT, NUMBER, codes.USUAL_VAT)
EMAIL = Field("buyer_email", labels.EMAIL, codes.convert(codes.EMAIL))
PHONE = Field("buyer_phone", labels.PHONE, PHONE_NUMBER, codes.USUAL_PHONE)
# The place of the first row below the address.
ROWS_TOP = 100
FIELDS: Sequence[tuple[Place, Field]] = (
    ((BUYER_LEFT, ROWS_TOP), REGISTRATION),
    ((TAX_LEFT, 99.6), TAX),
    ((VAT_LEFT, 115.3), VAT),
    ((BUYER_LEFT, 129.8), EMAIL),
    ((BUYER_LEFT, 141.8), PHONE),
)
# A place is exact across, and can be a pixel or two off down the page.
SAME_START = 0.3
SAME_OFFSET = 1.6


class Buyer(NamedTuple):
    """The parts of the buyer; what stands nowhere where it must is in none of them."""

    name: Lines
    address: Lines
    # The postal code and the city.
    place: Text | None
    details: Sequence[tuple[Field, Entry]]

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label."""
        for field, entry in self.details:
            if field.label not in labels.SHARED_LABELS:
                yield entry.label


def find_buyer(column: Text, top: float) -> Buyer:
    """Finds the parts below the row of the kind, whose top edge is given."""
    lines = column.within(top=top + BLOCK_TOP).lines
    names = list(takewhile(_is_name, lines))
    others = list(takewhile(_is_wide, lines[len(names) :]))
    if not _is_block(names, others):
        return Buyer((), (), None, list(_find_details(column, top)))
    *address, place = others
    moved = place.top + CITY_TO_ROWS - ROWS_TOP
    details = _find_details(column, max(top, moved))
    return Buyer(names, address, place, list(details))


def read_buyer(reader: Reader, buyer: Buyer) -> None:
    """Reads the buyer."""
    if buyer.name:
        reader.read_name("buyer_name", buyer.name)
    if buyer.address:
        reader.read_name("buyer_address", buyer.address)
    if buyer.place:
        _read_place(reader, buyer.place)
    for field, entry in buyer.details:
        reader.read_entry(entry, field)


def _read_place(reader: Reader, place: Text) -> None:
    """Reads the postal code and the city, each at its edge."""
    code, city = place.cut_before(CITY_LEFT)
    is_place = is_text_from(code, BUYER_LEFT, WIDE) and is_text_from(city, CITY_LEFT, WIDE)
    if not is_place or not reader.read_text("buyer_city", [city]):
        return
    labels.STATUS.warn_about_lines(reader.document, [city])
    convert = codes.convert(codes.POSTAL_CODE)
    if reader.document.data.read("buyer_postal_code", code, convert=convert):
        reader.check_form(code, codes.USUAL_POSTAL_CODE, "postal code")


def _is_name(line: Text) -> bool:
    return is_text_from(line, BUYER_LEFT, USUAL)


def _is_wide(line: Text) -> bool:
    return is_near(line.cells[0].size, WIDE, SAME_SIZE)


def _is_block(names: Lines, others: Lines) -> bool:
    """Tells whether the lines follow each other: those of the name, then the address in a larger font."""
    if not names or not others:
        return False
    is_name = are_following(names, LINE) and are_wrapped(names, WIDTH)
    *address, _ = others
    is_address = are_texts_from(address, BUYER_LEFT, WIDE) and are_following(others, ADDRESS_LINE)
    is_near_name = follows(names[-1], others[0], NAME_TO_ADDRESS)
    return is_name and is_address and is_near_name


def _find_details(column: Text, top: float) -> Iterator[tuple[Field, Entry]]:
    for place, field in FIELDS:
        entry = _find_entry(column, place, top)
        if entry:
            yield field, entry


def _find_entry(column: Text, place: Place, top: float) -> Entry | None:
    """Finds a label with its value by the place where it starts."""
    left, offset = place
    for cell in column.within(top=top + HIGHEST).cells:
        is_start = is_near(cell.left, left, SAME_START) and is_text_from(cell, left)
        if is_start and is_near(cell.top, top + offset, SAME_OFFSET):
            return split_entry(cell)
    return None
