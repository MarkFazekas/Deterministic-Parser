"""Finds and reads the seller and the buyer: a heading, a name in large letters, an address and labelled numbers.

In some designs, or older states of one, the tax number of the buyer has no label. It is the last line of the address,
and only its form tells it from the rest.
"""

from functools import partial
from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.billingo import codes
from deterministic_parser.schemas.invoice.billingo.entries import (
    BANK_NAME,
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
    follows,
    is_block,
    is_near,
    is_text,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

# At the start of a line.
OTHER_LABEL = r"^[^:,0-9]{1,40}:(?=\s|$)"
UNUSUAL_NUMBER = "unusual_number"
IBAN = "iban"
ANY_CODE = partial(parse_code, codes.CODE)


class PartyStyle(NamedTuple):
    """The measures of the seller and the buyer in one design. A distance is from the top of a line to the next top."""

    # Of the seller and of the buyer.
    lefts: tuple[float, float]
    name_size: float
    heading_to_name: float
    name_line: float
    name_to_address: float
    address_size: float
    address_line: float
    # To the first labelled number, which can be a label without a value beside it.
    address_to_numbers: float
    numbers_tolerance: float
    rows: RowStyle


class SellerLabels(NamedTuple):
    """The labels of the numbers of the seller."""

    tax_number: Label
    registration_number: Label
    eu_tax_number: Label
    account: Label
    bank_name: Label
    iban: Label
    swift: Label

    def tells_language(self, label: Text) -> bool:
        """Tells whether a label can show that the language is known. Many languages have the word "bank" in theirs."""
        shared = (self.iban, self.swift, self.bank_name)
        if any(known.is_known(label.text) for known in shared):
            return False
        is_account = self.account.is_known(label.text)
        return is_account or label.search(r"^BANK\s") is None


class Party(NamedTuple):
    """The parts of the seller or the buyer."""

    heading: Text
    name: Lines
    # With a tax number that has no label.
    address: Lines
    numbers: Lines
    style: PartyStyle

    @property
    def tax_number(self) -> Text | None:
        """The last line of the address, if it is a tax number."""
        last = self.address[-1] if self.address else None
        return last if last and _is_tax_number(last) else None

    def list_texts(self, labels: SellerLabels) -> Iterator[Text]:
        """Lists every text that may be a label and can show that the language is known."""
        yield self.heading
        yield from (*self.name, *self.address)
        for line in self.numbers:
            label = self.style.rows.find_label(line)
            if label is None or labels.tells_language(label):
                yield line

    @property
    def is_in_place(self) -> bool:
        """Tells whether every line of the name and the address stands where it must."""
        style = self.style
        if not self.name:
            return False
        if not follows(self.heading, self.name[0], style.heading_to_name):
            return False
        if not _is_below(self.name, self.address, style.name_to_address):
            return False
        is_whole = is_block(self.name, style.name_line)
        return is_whole and is_block(self.address, style.address_line)

    @property
    def has_numbers_in_place(self) -> bool:
        """Tells whether there are numbers, and they follow the address."""
        if not self.numbers or not self.address:
            return False
        style, last = self.style, self.address[-1]
        distance = style.address_to_numbers
        return follows(last, self.numbers[0], distance, tolerance=style.numbers_tolerance)


def list_seller_fields(labels: SellerLabels, separate: Iterable[Label]) -> Sequence[Field]:
    """Lists the numbers of the seller in the order in which they are printed.

    None of the separate labels stands in the name of a bank.
    """
    words = partial(parse_words, tuple(separate))
    above_registration, above_bank = ("seller_tax_number",), ("bank_account", IBAN)
    registration = partial(Field, "seller_registration_number", certain=codes.REGISTRATION_NUMBER)
    eu_tax_number = partial(Field, "seller_eu_tax_number", certain=codes.EU_TAX_NUMBER)
    account = partial(parse_code, codes.ACCOUNT)
    return [
        Field("seller_tax_number", labels.tax_number, ANY_CODE, codes.TAX_NUMBER),
        registration(labels.registration_number, ANY_CODE, above=above_registration),
        eu_tax_number(labels.eu_tax_number, ANY_CODE),
        Field("bank_account", labels.account, account, codes.ACCOUNT),
        Field(IBAN, labels.iban, partial(parse_code, codes.IBAN)),
        Field(BANK_NAME, labels.bank_name, words, "[^0-9@]+", above_bank),
        Field("swift", labels.swift, partial(parse_code, codes.SWIFT)),
    ]


def find_parties(headings: Text, block: Text, style: PartyStyle) -> Sequence[Party]:
    """Splits the block below the headings into its two columns, that of the seller and that of the buyer."""
    columns = block.cut_before(style.lefts[1])
    parts = zip(headings.cells, columns, style.lefts, strict=True)
    return [_split_party(*part, style) for part in parts]


def read_party(reader: Reader, role: str, party: Party, label: Label, clear: Iterable[Label]) -> None:
    """Reads the name and the address without the tax number, if they are certain.

    In an unknown language, another label in them may mean anything.
    """
    if not (party.name or party.address):
        reader.claim(party.heading, label)
        return
    address = party.address
    if party.tax_number:
        address = address[:-1]
    texts = (*party.name, *address)
    has_label = any(line.search(OTHER_LABEL) for line in texts)
    if has_label and reader.is_foreign:
        return
    # The number of a company in the middle of an address may be that of somebody else.
    is_certain = party.is_in_place and not any(map(_is_tax_number, texts))
    if not is_certain or not reader.claim(party.heading, label):
        return
    read_block = partial(_read_block, reader, tuple(clear))
    read_block(f"{role}_name", party.name)
    read_block(f"{role}_address", address)


def read_buyer(reader: Reader, buyer: Party, label: Label, clear: Iterable[Label]) -> bool:
    """Reads the buyer with a tax number that has no label, and tells whether it can have another one with a label."""
    number = buyer.tax_number
    if number and buyer.numbers:
        # Two numbers, or an address that has one.
        reader.claim(buyer.heading, label)
        return False
    read_party(reader, "buyer", buyer, label, clear)
    if buyer.is_in_place:
        reader.document.data.read("buyer_tax_number", number)
    return True


def read_numbers(reader: Reader, party: Party, fields: Sequence[Field], width: float) -> None:
    """Reads the labelled numbers below the address."""
    if not party.has_numbers_in_place:
        return
    entries = split_entries(party.numbers, party.style.rows, width)
    find_names = name_by_form if reader.is_foreign else name_by_wording
    names = find_names(entries, fields)
    read_entries(reader, entries, names)
    for entry, field in zip(entries, names, strict=False):
        # Another text is a leftover already.
        if field and field.parse(entry) is not None:
            _check_form(reader, entry, field)


def _split_party(heading: Text, column: Text, left: float, style: PartyStyle) -> Party:
    lines = [line for line in column.lines if is_near(line.left, left)]
    above = list(takewhile(style.rows.has_no_label, lines))
    name = _take_size(above, style.name_size)
    address = _take_size(above[len(name) :], style.address_size)
    return Party(heading, name, address, lines[len(above) :], style)


def _take_size(lines: Lines, size: float) -> Lines:
    return list(takewhile(lambda line: is_text(line, size), lines))


def _is_below(above: Lines, lines: Lines, distance: float) -> bool:
    """Tells whether the lines, if there are any, follow the last one above them."""
    if not lines:
        return True
    return follows(above[-1], lines[0], distance)


def _is_tax_number(line: Text) -> bool:
    return codes.fits(codes.BUYER_TAX_NUMBER, line.text)


def _read_block(reader: Reader, clear: Iterable[Label], name: str, lines: Lines) -> None:
    """Reads a name or an address, and warns about each line that may be a tax number in a form that nobody knows."""
    if not read_free_text(reader.document, name, lines, clear=clear):
        return
    for line in lines:
        if codes.fits(codes.OTHER_NUMBER, line.text):
            message = f'"{line.text}" is read as a part of a name or an address, but it may be another number.'
            reader.document.warn(UNUSUAL_NUMBER, message, line)
        else:
            reader.status.warn_about_lines(reader.document, [line])


def _check_form(reader: Reader, entry: Entry, field: Field) -> None:
    """Warns if only the label tells which number it is. Something else could touch it."""
    number, place = entry.joined, entry.parts[0]
    if field.name == IBAN:
        if not is_valid_iban(number.replace("-", "")):
            message = "The IBAN is not valid: its check digits or its form are wrong. It is returned as it is printed."
            reader.document.warn("invalid_iban", message, place)
        return
    if field.name != BANK_NAME:
        role = f"this number ({field.label.role})"
        warn_about_form(reader.document, place, role, field.certain or codes.USUAL_SWIFT, number)
