"""Reads the seller, the buyer and the address to which the document is sent."""

from itertools import pairwise, takewhile, zip_longest
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text, warn_about_line
from deterministic_parser.schemas.invoice.netfone.v0001.frame import (
    BUYER_LABEL_LEFT,
    BUYER_LEFT,
    HEAD,
    PARTY_GAP,
    SELLER_LEFT,
    can_go_on,
    follows,
    is_near,
    starts_at,
    take_run,
)
from deterministic_parser.schemas.invoice.netfone.v0001.labels import (
    BANK,
    BUYER,
    CLEAR_LABELS,
    CONTACT,
    EMAIL,
    PHONE,
    SHARED_LABELS,
    STATUS,
    TAX_NUMBER,
    WEBSITE,
)
from deterministic_parser.schemas.invoice.netfone.v0001.values import (
    parse_account,
    parse_code,
    parse_email,
    parse_name,
    parse_phone,
    parse_tax_number,
    parse_website,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.netfone.v0001.claims import Claims

    type Parse = Callable[[str], str | None]
    type Labels = Sequence[Label]

LINE = 9
# From the last line of the seller to the heading of the contact.
TO_CONTACT = 12.9
# The top of the first line of each block, which never moves in the originals.
SELLER_TOP = 110.2
BUYER_TOP = 44.8
MAILING_TOP = 135.1
# The height that a buyer can have before the mailing address moves down.
BUYER_SPACE = 48
SELLER_WIDTH = 236
BUYER_WIDTH = 233
# Six digits or more, also in groups. That is no postal code or number of a street, but it can be a tax number.
LONG_NUMBER = "[0-9](?:[ ./-]?[0-9]){5}"

SELLER_FIELDS: Mapping[Label, str] = MappingProxyType(
    {
        BANK: "seller_bank",
        TAX_NUMBER: "seller_tax_number",
        PHONE: "seller_phone",
        EMAIL: "seller_email",
        WEBSITE: "seller_website",
    }
)
# In an unknown language, the form of a value tells which one it is. No value has two of these forms.
FORMS: Mapping[Label, Parse] = MappingProxyType(
    {TAX_NUMBER: parse_tax_number, PHONE: parse_phone, EMAIL: parse_email, WEBSITE: parse_website}
)


class Field(NamedTuple):
    """A label with a colon, and what stands behind it on the same line."""

    label: Text
    rest: Text


class Seller(NamedTuple):
    """The lines of the seller: those without a label, then the bank with its account, and the contact."""

    names: Sequence[Text]
    details: Sequence[Text]
    heading: Text | None
    contacts: Sequence[Text]


class Buyer(NamedTuple):
    """The label of the buyer, the lines of its name and address, its tax number and the mailing address."""

    label: Text | None
    names: Sequence[Text]
    tax_number: Field | None
    mailing: Sequence[Text]


class Parties(NamedTuple):
    """The seller and the buyer."""

    seller: Seller
    buyer: Buyer

    def list_labels(self) -> Iterator[Text]:
        """Lists the labels, but not those that many languages have."""
        yield from filter(None, (self.buyer.label, self.seller.heading))
        lines = (*self.seller.details, *self.seller.contacts)
        fields = [*map(split_field, lines), self.buyer.tax_number]
        for field in filter(None, fields):
            printed = field.label.text
            if not any(label.is_known(printed) for label in SHARED_LABELS):
                yield field.label


def split_field(line: Text) -> Field | None:
    """Splits a line behind its first colon, if there are only words before the colon and something behind it."""
    label = line.search("^[^:0-9]+:")
    rest = line.leave_out(label) if label else None
    return Field(label, rest) if label and rest and line.is_single else None


def find_parties(region: Text) -> Parties:
    """Finds the lines of both parties above the table."""
    left = _list_lines(region.take_column(right=PARTY_GAP), SELLER_LEFT)
    right = _list_lines(region.take_column(left=BUYER_LEFT - LINE), BUYER_LEFT)
    in_column = (cell for cell in region.cells if starts_at(cell, BUYER_LABEL_LEFT, HEAD))
    labels = [cell for cell in in_column if is_near(cell.top, BUYER_TOP, 1)]
    label = labels[0] if labels else None
    return Parties(_find_seller(left), _find_buyer(label, right))


def _list_lines(column: Text, edge: float) -> Sequence[Text]:
    return [line for line in column.lines if starts_at(line, edge, HEAD)]


def _find_seller(lines: Sequence[Text]) -> Seller:
    block = _take_block(lines, SELLER_TOP)
    names = list(takewhile(_has_no_label, block))
    details = block[len(names) :]
    contact = _take_contact(block, lines[len(block) :])
    heading = contact[0] if contact else None
    return Seller(names, details, heading, contact[1:])


def _has_no_label(line: Text) -> bool:
    return split_field(line) is None


def _take_contact(block: Sequence[Text], rest: Sequence[Text]) -> Sequence[Text]:
    if not block or not rest:
        return ()
    is_below = follows(block[-1], rest[0], TO_CONTACT)
    return take_run(rest, LINE) if is_below else ()


def _find_buyer(label: Text | None, lines: Sequence[Text]) -> Buyer:
    block = _take_block(lines, BUYER_TOP)
    lowered = max(0, LINE * len(block) - BUYER_SPACE)
    mailing = _take_block(lines[len(block) :], MAILING_TOP + lowered)
    field = split_field(block[-1]) if block else None
    names = block[:-1] if field else block
    return Buyer(label, names, field, mailing)


def _take_block(lines: Sequence[Text], top: float) -> Sequence[Text]:
    if not lines or not is_near(lines[0].top, top, 1):
        return ()
    return take_run(lines, LINE)


def read_parties(claims: Claims, parties: Parties) -> None:
    """Reads both parties. A label that is not known leaves what belongs to it."""
    seller, buyer = parties
    _read_name(claims, "seller", seller.names, SELLER_WIDTH)
    _read_fields(claims, seller.details, (BANK, TAX_NUMBER))
    if seller.heading and claims.label(seller.heading, CONTACT):
        _read_fields(claims, seller.contacts, (PHONE, EMAIL, WEBSITE))
    if buyer.label is None or not claims.label(buyer.label, BUYER):
        return
    _read_name(claims, "buyer", buyer.names, BUYER_WIDTH)
    _read_text(claims.document, "mailing_address", buyer.mailing)
    if buyer.tax_number and _can_be(claims, buyer.tax_number, TAX_NUMBER):
        _read_field(claims, buyer.tax_number, TAX_NUMBER, "buyer_tax_number")


def _read_name(claims: Claims, party: str, lines: Sequence[Text], width: float) -> None:
    """Reads the first line as the name and the others as the address, if the name cannot go on at the second line."""
    first_two = pairwise(lines[:2])
    if any(can_go_on(*pair, width) for pair in first_two):
        return
    document = claims.document
    if _read_text(document, f"{party}_name", lines[:1]):
        _read_text(document, f"{party}_address", lines[1:])


def _read_text(document: Document, name: str, lines: Sequence[Text]) -> bool:
    """Reads lines without labels, and warns about those that may be something else."""
    is_read = read_free_text(document, name, lines, clear=CLEAR_LABELS)
    if is_read:
        STATUS.warn_about_lines(document, lines)
        for line in lines:
            if line.search(LONG_NUMBER):
                warn_about_line(document, line)
    return is_read


def _read_fields(claims: Claims, lines: Sequence[Text], labels: Sequence[Label]) -> None:
    """Reads the labelled lines that are in the order of the layout, and the account below the bank."""
    rest = list(labels)
    above: Label | None = None
    for line, below in zip_longest(lines, lines[1:]):
        field = split_field(line)
        if field is None:
            _read_account(claims, line, above)
            above = None
            continue
        above = _identify(claims, field, rest, below)
        if above:
            rest = rest[rest.index(above) + 1 :]
            _read_field(claims, field, above, SELLER_FIELDS[above])


def _read_account(claims: Claims, line: Text, above: Label | None) -> None:
    """Reads the account, which has no label, below the name of the bank."""
    if above == BANK:
        claims.document.data.read("seller_bank_account", line, convert=parse_account)


def _identify(claims: Claims, field: Field, labels: Labels, below: Text | None) -> Label | None:
    """Finds out which field it is: by its label in a known language, and by its form in another one."""
    if below and claims.is_foreign and parse_account(below.text):
        return BANK if BANK in labels else None
    fitting = (label for label in labels if _can_be(claims, field, label))
    return next(fitting, None)


def _can_be(claims: Claims, field: Field, label: Label) -> bool:
    """Tells whether a field has the known wording of a label, or in an unknown language the form of its value."""
    if not claims.is_foreign:
        return label.is_known(field.label.text)
    parse = FORMS.get(label)
    return parse is not None and parse(field.rest.text) is not None


def _read_field(claims: Claims, field: Field, label: Label, name: str) -> None:
    printed = field.rest
    convert = FORMS.get(label, parse_name)
    # The number of another country has another form.
    is_unusual = label == TAX_NUMBER and convert(printed.text) is None
    if is_unusual:
        convert = parse_code
    has_form = convert(printed.text) is not None
    if not has_form or not claims.label(field.label, label):
        return
    claims.document.data.read(name, printed, convert=convert)
    if label == BANK:
        STATUS.warn_about_lines(claims.document, [printed])
    if is_unusual:
        message = f'"{printed.text}" does not have the usual form of a tax number.'
        claims.document.warn("unusual_number", message, printed)
