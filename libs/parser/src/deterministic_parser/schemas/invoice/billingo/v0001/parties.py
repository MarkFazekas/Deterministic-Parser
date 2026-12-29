"""Finds and reads the seller and the buyer: a heading, a name in large letters, an address and labelled numbers.

The older state of the design has the tax number of the buyer without a label, as the last line of the address.
"""

from functools import partial
from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.billingo import codes
from deterministic_parser.schemas.invoice.billingo.entries import (
    Entry,
    Field,
    RowStyle,
    name_by_form,
    name_by_wording,
    parse_code,
    parse_words,
    read_entries,
    split_entries,
)
from deterministic_parser.schemas.invoice.billingo.geometry import (
    are_different,
    follows,
    is_block,
    is_near,
    is_text,
)
from deterministic_parser.schemas.invoice.billingo.v0001 import labels
from deterministic_parser.schemas.invoice.billingo.v0001.codes import (
    BUYER_TAX_NUMBER,
    EU_TAX_NUMBER,
    IBAN,
    LONG_NUMBER,
    REGISTRATION_NUMBER,
)
from deterministic_parser.schemas.invoice.billingo.v0001.frame import LEFT, LINE, SECOND_LEFT, SMALL, USUAL

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

NAME_SIZE = 14.4
HEADING_TO_NAME = 27
NAME_LINE = 16.8
NAME_TO_ADDRESS = 21.1
# To the first labelled number, which can be a label without a value beside it.
ADDRESS_TO_NUMBERS = 21.8
NUMBERS_TOLERANCE = 2
# At the start of a line.
OTHER_LABEL = r"^[^:,0-9]{1,40}:(?=\s|$)"
UNUSUAL_NUMBER = "unusual_number"
ROW = 13.2
ROW_TOLERANCE = 3
ROWS = RowStyle(SMALL, USUAL, ROW, ROW_TOLERANCE)
SELLER_WIDTH = 254.2
BUYER_WIDTH = 241.4
PARSE_WORDS = partial(parse_words, labels.SEPARATE_LABELS)
ANY_CODE = partial(parse_code, codes.CODE)
BUYER_FIELDS = (Field("buyer_tax_number", labels.TAX_NUMBER, ANY_CODE, BUYER_TAX_NUMBER),)
# In the order in which they are printed.
SELLER_FIELDS = (
    Field("seller_tax_number", labels.TAX_NUMBER, ANY_CODE, codes.TAX_NUMBER),
    Field(
        "seller_registration_number",
        labels.REGISTRATION_NUMBER,
        ANY_CODE,
        REGISTRATION_NUMBER,
        above=("seller_tax_number",),
    ),
    Field("seller_eu_tax_number", labels.EU_TAX_NUMBER, ANY_CODE, EU_TAX_NUMBER),
    Field("bank_account", labels.ACCOUNT, partial(parse_code, codes.ACCOUNT), codes.ACCOUNT),
    Field("iban", labels.IBAN, partial(parse_code, IBAN)),
    Field("bank_name", labels.BANK_NAME, PARSE_WORDS, "[^0-9@]+", above=("bank_account", "iban")),
    Field("swift", labels.SWIFT, partial(parse_code, codes.SWIFT)),
)


class Party(NamedTuple):
    """The parts of the seller or the buyer."""

    heading: Text
    name: Lines
    address: Lines
    numbers: Lines

    @property
    def is_in_place(self) -> bool:
        """Tells whether every line of the name and the address stands where it must."""
        name, address = self.name, self.address
        if not name or not follows(self.heading, name[0], HEADING_TO_NAME):
            return False
        is_whole = is_block(name, NAME_LINE) and is_block(address, LINE)
        last, first = name[-1], address[:1]
        return is_whole and all(follows(last, line, NAME_TO_ADDRESS) for line in first)

    @property
    def has_numbers_in_place(self) -> bool:
        """Tells whether the numbers follow the address."""
        first = self.numbers[0]
        above = self.address[-1:]
        return any(follows(line, first, ADDRESS_TO_NUMBERS, tolerance=NUMBERS_TOLERANCE) for line in above)


def find_parties(headings: Text, block: Text) -> tuple[Party, Party]:
    """Splits the block below the headings into its two columns."""
    seller, buyer = headings.cells
    left, right = block.cut_before(SECOND_LEFT)
    return _split_party(seller, left, LEFT), _split_party(buyer, right, SECOND_LEFT)


def read_parties(reader: Reader, seller: Party, buyer: Party) -> None:
    """Reads both, as far as they are certain."""
    if not are_different((seller.heading, buyer.heading)):
        return
    _read_party(reader, "seller", seller, labels.SELLER)
    _read_numbers(reader, seller, SELLER_FIELDS, SELLER_WIDTH)
    without_number, number = _split_tax_number(buyer)
    if number and buyer.numbers:
        # Two numbers, or an address that has one.
        reader.claim(buyer.heading, labels.BUYER)
        return
    _read_party(reader, "buyer", without_number, labels.BUYER)
    reader.document.data.read("buyer_tax_number", number)
    _read_numbers(reader, buyer, BUYER_FIELDS, BUYER_WIDTH)


def _split_party(heading: Text, column: Text, left: float) -> Party:
    lines = [line for line in column.lines if is_near(line.left, left)]
    above = list(takewhile(ROWS.has_no_label, lines))
    name = _take_size(above, NAME_SIZE)
    address = _take_size(above[len(name) :], USUAL)
    return Party(heading, name, address, lines[len(above) :])


def _take_size(lines: Lines, size: float) -> Lines:
    return list(takewhile(lambda line: is_text(line, size), lines))


def _split_tax_number(party: Party) -> tuple[Party, Text | None]:
    """Takes a tax number without a label from the end of the address."""
    if not party.address:
        return party, None
    *lines, last = party.address
    if not codes.fits(BUYER_TAX_NUMBER, last.text):
        return party, None
    return party._replace(address=lines), last


def _read_party(reader: Reader, role: str, party: Party, label: Label) -> None:
    """Reads the name and the address. In an unknown language, another label in them may mean anything."""
    is_empty = not (party.name or party.address)
    if is_empty:
        reader.claim(party.heading, label)
        return
    texts = (*party.name, *party.address)
    has_label = any(line.search(OTHER_LABEL) for line in texts)
    # The number of a company in the middle of an address may be that of somebody else.
    numbers = [line for line in texts if codes.fits(BUYER_TAX_NUMBER, line.text)]
    if not party.is_in_place or numbers or (reader.is_foreign and has_label):
        return
    if not reader.claim(party.heading, label):
        return
    document = reader.document
    read_free_text(document, f"{role}_name", party.name, clear=labels.CLEAR_LABELS)
    read_free_text(document, f"{role}_address", party.address, clear=labels.CLEAR_LABELS)
    for last in party.address[-1:]:
        if codes.fits(LONG_NUMBER, last.text):
            message = f'"{last.text}" is read as the end of an address, but it may be another number.'
            document.warn(UNUSUAL_NUMBER, message, last)


def _read_numbers(reader: Reader, party: Party, fields: Sequence[Field], width: float) -> None:
    if not party.numbers or not party.has_numbers_in_place:
        return
    entries = split_entries(party.numbers, ROWS, width)
    find_names = name_by_form if reader.is_foreign else name_by_wording
    names = find_names(entries, fields)
    read_entries(reader, entries, names)
    for entry, field in zip(entries, names, strict=False):
        if field and field.parse is not PARSE_WORDS:
            _check_form(reader, entry, field)


def _check_form(reader: Reader, entry: Entry, field: Field) -> None:
    """Warns if only the label tells which number it is. Something else could touch it."""
    number = entry.joined
    is_usual = field.certain is None or codes.fits(field.certain, number)
    # Another text is a leftover already.
    if field.parse(entry) is None or is_usual:
        return
    message = f'"{number}" does not have the usual form of this number: {field.label.role}.'
    reader.document.warn(UNUSUAL_NUMBER, message, entry.parts[0])
