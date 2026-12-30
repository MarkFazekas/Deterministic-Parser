"""Reads the seller and its bank, whose lines end at the right edge and have no labels.

The size of a line and the footer, which repeats most of them, tell what each of them is. The footer does not have the
numbers of the seller, so these come back as they are printed.
"""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.billzone.v0001 import labels
from deterministic_parser.schemas.invoice.billzone.v0001.doubts import warn_about_form
from deterministic_parser.schemas.invoice.billzone.v0001.footer import parse_bank, take_expected
from deterministic_parser.schemas.invoice.billzone.v0001.parsing import (
    parse_code,
    parse_company_number,
    parse_method,
    parse_website,
)
from deterministic_parser.schemas.invoice.billzone.v0001.places import (
    ISSUER,
    SELLER,
    TABLE,
    are_even,
    follows,
    is_between,
    is_near,
    is_text_to,
)
from deterministic_parser.schemas.invoice.billzone.v0001.reader import has_clear_label

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.footer import Bank
    from deterministic_parser.schemas.invoice.billzone.v0001.places import Lines
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader

RIGHT = 571.9
# The name of the seller starts below this edge.
ISSUER_BOTTOM = 69
ISSUER_RIGHT = 570
PAYMENT_RIGHT = 572.5
# From the top of one line to the top of the next.
NAME_TOP = (70, 72)
NAME_LINE = (13.5, 15)
NAME_TO_ADDRESS = (26.5, 29.5)
LINE = (11, 14)
NUMBER_TO_LABEL = (12.5, 14.5)
LABEL_TO_BANK = (10, 11.5)
MOST_NUMBERS = 2
BEFORE_BANK = " - "
BANK_FIELDS = ("bank_account", "bank_iban", "bank_swift_code")


class Seller(NamedTuple):
    """The lines of the seller, by what they are."""

    name: Lines
    address: Lines
    website: Text | None
    numbers: Lines

    @property
    def is_in_place(self) -> bool:
        """Tells whether the lines follow each other as in the layout."""
        website = [self.website] if self.website else []
        small = [*self.address, *website, *self.numbers]
        is_below = follows(self.name[-1], small[0], NAME_TO_ADDRESS)
        is_at_top = is_between(self.name[0].top, NAME_TOP)
        are_lines = are_even(self.name, NAME_LINE) and are_even(small, LINE)
        return is_at_top and is_below and are_lines

    @property
    def has_numbers(self) -> bool:
        """Tells whether the lines without a meaning have the form of a number of a company."""
        are_numbers = all(parse_company_number(line.text) for line in self.numbers)
        return are_numbers and len(self.numbers) <= MOST_NUMBERS

    @property
    def expected(self) -> Sequence[str]:
        """What the footer repeats, without the bank."""
        parts = [_join(self.name), _join(self.address)]
        if self.website:
            parts.append(f"{self.website.text};")
        return parts


def read_top(reader: Reader, block: Text, footer: Lines) -> bool:
    """Reads the block at the top right, and tells whether the footer has the same texts."""
    issuer = block.within(bottom=ISSUER_BOTTOM)
    if is_near(issuer.size, ISSUER) and is_near(issuer.right, ISSUER_RIGHT):
        reader.claim(issuer, labels.ISSUER)
    lines = block.within(top=ISSUER_BOTTOM).lines
    if not lines:
        return not footer
    headings = [line for line in lines if line.find_words(labels.PAYMENT.first)]
    end = lines.index(headings[0]) if headings else len(lines)
    seller = _find_seller(lines[:end])
    rest = take_expected(footer, seller.expected) if seller else None
    if seller is None or rest is None or not _read_seller(reader, seller):
        return False
    if not headings:
        return not rest
    is_in_place = follows(lines[end - 1], lines[end], NUMBER_TO_LABEL)
    return is_in_place and _read_bank(reader, lines[end:], parse_bank(rest))


def _find_seller(lines: Lines) -> Seller | None:
    """Tells the lines apart, or returns nothing if one of them does not stand where it must be."""
    name = [line for line in lines if is_text_to(line, RIGHT, SELLER)]
    address = [line for line in lines if is_text_to(line, RIGHT, TABLE)]
    others = [line for line in lines if is_text_to(line, RIGHT)]
    # So a line of another size or at another edge, or one between the others, is noticed.
    is_ordered = [*name, *address, *others] == list(lines)
    if not name or not address or not is_ordered:
        return None
    has_website = bool(others) and parse_website(others[0].text)
    website = others.pop(0) if has_website else None
    seller = Seller(name, address, website, others)
    return seller if seller.is_in_place and seller.has_numbers else None


def _read_seller(reader: Reader, seller: Seller) -> bool:
    document = reader.document
    has_name = read_free_text(document, "seller_name", seller.name, clear=labels.CLEAR_LABELS)
    has_address = read_free_text(document, "seller_address", seller.address, clear=labels.CLEAR_LABELS)
    document.data.read("seller_website", seller.website)
    document.data.read("seller_numbers", *seller.numbers)
    for number in seller.numbers:
        warn_about_form(document, "seller_numbers", number)
    labels.STATUS.warn_about_lines(document, [*seller.name, *seller.address])
    return has_name and has_address


def _read_bank(reader: Reader, lines: Lines, bank: Bank | None) -> bool:
    """Reads the way of payment and the lines of the bank, if the footer says the same."""
    if bank is None or not _is_block(lines):
        return False
    heading, first, *numbers = lines
    name = _find_bank_name(first, bank)
    named = _name_numbers(numbers, bank, has_name=name is not None)
    if named is None or first.text in bank.plain:
        return False
    if has_clear_label(first):
        return False
    if not reader.claim(heading, labels.PAYMENT):
        return False
    _read_method(reader, first, name)
    for field, line in named.items():
        reader.document.data.read(field, line)
    return True


def _is_block(lines: Lines) -> bool:
    """Tells whether there are lines right below the heading, and all end at the edge."""
    heading, *others = lines
    are_texts = all(is_text_to(line, RIGHT) for line in others)
    if not others or not are_texts:
        return False
    is_below = follows(heading, others[0], LABEL_TO_BANK)
    is_at_edge = is_near(heading.right, PAYMENT_RIGHT)
    return is_below and is_at_edge and are_even(others, LINE)


def _read_method(reader: Reader, line: Text, name: Text | None) -> None:
    """Reads the way of payment, and the name of the bank behind it."""
    data = reader.document.data
    if name is None:
        data.read("payment_method", line, convert=parse_method)
        labels.STATUS.warn_about_method(reader.document, line)
        return
    before = line.leave_out(name)
    labels.STATUS.warn_about_method(reader.document, before)
    dash = before.search("-$")
    if dash:
        data.read("payment_method", before.leave_out(dash), convert=parse_method)
        data.read("bank_name", name)
        labels.STATUS.warn_about_lines(reader.document, [name])
        reader.document.fixed_text(dash, dash.text)


def _name_numbers(lines: Lines, bank: Bank, *, has_name: bool) -> Mapping[str, Text] | None:
    """Tells the lines apart with the footer, or returns nothing if they are not exactly those of the footer."""
    accounts = bank.plain[1:] if has_name else bank.plain
    are_codes = all(map(parse_code, accounts))
    if len(accounts) > 1 or not are_codes:
        return None
    texts = ("".join(accounts), bank.iban, bank.swift)
    parts = zip(BANK_FIELDS, texts, strict=True)
    printed = {field: text for field, text in parts if text}
    if [line.text for line in lines] != list(printed.values()):
        return None
    return dict(zip(printed, lines, strict=True))


def _find_bank_name(line: Text, bank: Bank) -> Text | None:
    """Finds the name of the bank behind the way of payment. Only the footer tells it from a part of the latter."""
    name = bank.plain[0] if bank.plain else None
    ending = f"{BEFORE_BANK}{name}"
    if name is None or not line.text.endswith(ending):
        return None
    return line.search(f"{re.escape(name)}$")


def _join(lines: Lines) -> str:
    return "".join(line.text for line in lines)
