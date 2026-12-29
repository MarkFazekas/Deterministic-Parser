"""Finds and reads the seller and the buyer: a heading, a name in large letters, an address, and the seller's numbers.

The tax number of the buyer has no label. It is the last line of the address, and only its form tells it from the rest.
"""

from functools import partial
from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.billingo.v0003 import codes, labels
from deterministic_parser.schemas.invoice.billingo.v0003.entries import (
    Entry,
    Field,
    find_label,
    name_by_form,
    name_by_wording,
    read_entries,
    split_entries,
)
from deterministic_parser.schemas.invoice.billingo.v0003.frame import (
    LEFT,
    LINE,
    SECOND_LEFT,
    are_different,
    follows,
    is_block,
    is_near,
    is_text,
    join,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.v0003.frame import Lines
    from deterministic_parser.schemas.invoice.billingo.v0003.reader import Reader

NAME_SIZE = 12
HEADING_TO_NAME = 12.5
NAME_LINE = 14.2
NAME_TO_ADDRESS = 16.1
# To the first labelled number, which can be a label without a value beside it.
ADDRESS_TO_NUMBERS = 17.8
# At the start of a line.
OTHER_LABEL = r"^[^:,0-9]{1,40}:(?=\s|$)"
UNUSUAL_NUMBER = "unusual_number"
SELLER_WIDTH = 256
CLEAR_LABELS = (*labels.CLEAR_LABELS, labels.REGISTRATION_NUMBER)


def parse_code(form: str, entry: Entry) -> str | None:
    """Understands a code, which is broken at the ends of its lines."""
    code = entry.joined
    is_date = codes.fits(codes.ANY_DATE, code)
    return code if codes.fits(form, code) and not is_date else None


def parse_words(entry: Entry) -> str | None:
    """Understands words, which keep their line breaks."""
    words = join(entry.parts, "\n")
    has_label = any(map(_has_separate_label, entry.parts))
    return words if codes.is_words(words) and not has_label else None


def _has_separate_label(part: Text) -> bool:
    printed = [wording for label in labels.SEPARATE_LABELS for wording in label.wordings]
    wordings = [wording.rstrip(":") for wording in printed]
    return any(part.find_words(wording, any_case=True) for wording in wordings)


ANY_CODE = partial(parse_code, codes.CODE)
# In the order in which they are printed.
SELLER_FIELDS = (
    Field("seller_tax_number", labels.TAX_NUMBER, ANY_CODE, codes.TAX_NUMBER),
    Field(
        "seller_registration_number",
        labels.REGISTRATION_NUMBER,
        ANY_CODE,
        codes.REGISTRATION_NUMBER,
        above=("seller_tax_number",),
    ),
    Field("seller_eu_tax_number", labels.EU_TAX_NUMBER, ANY_CODE, codes.EU_TAX_NUMBER),
    Field("bank_account", labels.ACCOUNT, partial(parse_code, codes.ACCOUNT), codes.ACCOUNT),
    Field("iban", labels.IBAN, partial(parse_code, codes.IBAN)),
    Field("bank_name", labels.BANK_NAME, parse_words, "[^0-9@]+", above=("bank_account", "iban")),
    Field("swift", labels.SWIFT, partial(parse_code, codes.SWIFT)),
)


class Party(NamedTuple):
    """The parts of the seller or the buyer."""

    heading: Text
    name: Lines
    # With the tax number of the buyer.
    address: Lines
    numbers: Lines

    @property
    def tax_number(self) -> Text | None:
        """The line of the address that is a tax number, if it is the last one."""
        return _find_tax_number(self.address[-1:])

    @property
    def is_in_place(self) -> bool:
        """Tells whether every line of the name and the address stands where it must."""
        name, address = self.name, self.address
        if not name:
            return False
        if not follows(self.heading, name[0], HEADING_TO_NAME):
            return False
        last = name[-1]
        if address and not follows(last, address[0], NAME_TO_ADDRESS):
            return False
        return is_block(name, NAME_LINE) and is_block(address, LINE)

    @property
    def has_numbers_in_place(self) -> bool:
        """Tells whether the numbers follow the address."""
        if not (self.numbers and self.address):
            return False
        last = self.address[-1]
        return follows(last, self.numbers[0], ADDRESS_TO_NUMBERS)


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
    _read_numbers(reader, seller)
    if _read_party(reader, "buyer", buyer, labels.BUYER):
        reader.document.data.read("buyer_tax_number", buyer.tax_number)


def _split_party(heading: Text, column: Text, left: float) -> Party:
    lines = [line for line in column.lines if is_near(line.left, left)]
    above = list(takewhile(_has_no_label, lines))
    name = list(takewhile(lambda line: is_text(line, NAME_SIZE), above))
    address = list(takewhile(is_text, above[len(name) :]))
    return Party(heading, name, address, lines[len(above) :])


def _find_tax_number(lines: Lines) -> Text | None:
    """Finds the line that is a tax number."""
    for line in lines:
        if codes.fits(codes.BUYER_TAX_NUMBER, line.text):
            return line
    return None


def _has_no_label(line: Text) -> bool:
    return find_label(line) is None


def _read_party(reader: Reader, role: str, party: Party, label: Label) -> bool:
    """Reads the name and the address without the tax number, and tells whether they are certain.

    In an unknown language, another label in them may mean anything.
    """
    if not (party.name or party.address):
        return reader.claim(party.heading, label)
    address = [line for line in party.address if line != party.tax_number]
    texts = (*party.name, *address)
    has_label = any(line.search(OTHER_LABEL) for line in texts)
    if not party.is_in_place or (reader.is_foreign and has_label):
        return False
    # The number of a company in the middle of an address may be that of somebody else.
    if _find_tax_number(texts):
        return False
    if not reader.claim(party.heading, label):
        return False
    document = reader.document
    read_free_text(document, f"{role}_name", party.name, clear=CLEAR_LABELS)
    if read_free_text(document, f"{role}_address", address, clear=CLEAR_LABELS):
        _warn_about_numbers(reader, party)
    return True


def _warn_about_numbers(reader: Reader, party: Party) -> None:
    """Warns about each line of an address that may be a tax number in a form that nobody knows."""
    for line in party.address:
        # Only at the end of the address can a short one be a tax number.
        is_last = line == party.address[-1]
        form = codes.LAST_NUMBER if is_last else codes.LONG_NUMBER
        if line != party.tax_number and codes.fits(form, line.text):
            message = f'"{line.text}" is read as a part of an address, but it may be another number.'
            reader.document.warn(UNUSUAL_NUMBER, message, line)


def _read_numbers(reader: Reader, seller: Party) -> None:
    if not seller.has_numbers_in_place:
        return
    entries = split_entries(seller.numbers, SELLER_WIDTH)
    find_names = name_by_form if reader.is_foreign else name_by_wording
    names = find_names(entries, SELLER_FIELDS)
    read_entries(reader, entries, names)
    for entry, field in zip(entries, names, strict=False):
        # Another text is a leftover already.
        if field and field.parse(entry) is not None:
            _check_form(reader, entry, field)


def _check_form(reader: Reader, entry: Entry, field: Field) -> None:
    """Warns if only the label tells which number it is. Something else could touch it."""
    number, place = entry.joined, entry.parts[0]
    if field.label == labels.IBAN:
        if not is_valid_iban(number.replace("-", "")):
            message = "The IBAN is not valid: its check digits or its form are wrong. It is returned as it is printed."
            reader.document.warn("invalid_iban", message, place)
        return
    form = field.certain or codes.USUAL_SWIFT
    if field.label != labels.BANK_NAME and not codes.fits(form, number):
        message = f'"{number}" does not have the usual form of this number: {field.label.role}.'
        reader.document.warn(UNUSUAL_NUMBER, message, place)
