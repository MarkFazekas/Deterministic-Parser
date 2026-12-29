"""Reads the mailing address and the phone of the seller, which stand above the note of the service."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import PHONE as PHONE_FORM
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import FOOTER, LEFT, ends_at, is_text
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import MAIL, PHONE, STATUS
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.footer import Page
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader

RIGHT = 261.9
WIDTH = RIGHT - LEFT
PHONE_ENTRY = Form(PHONE, PHONE_FORM, WIDTH)
# Any text without another label. An address has a digit.
MAIL_ENTRY = Form(MAIL, "(?:[^:]|:(?=[0-9]))+", WIDTH, certain="[^@]*[0-9][^@]*")


def read_contacts(reader: Reader, pages: Sequence[Page]) -> None:
    """Reads the contacts, which every page repeats."""
    first, *others = pages
    if not first.contacts or not _are_lines(first.contacts):
        return
    above, phone = reader.split_last(first.contacts, PHONE_ENTRY)
    rest, mail = reader.split_last(above, MAIL_ENTRY)
    if rest:
        return
    if phone and reader.claim(phone.wording, PHONE):
        reader.document.data.read("seller_phone", *phone.parts)
    if mail and reader.claim(mail.wording, MAIL):
        reader.document.data.read("seller_mailing_address", *mail.parts)
        STATUS.warn_about_lines(reader.document, mail.parts)
    for other in others:
        reader.repeat(first.contacts, other.contacts)


def _are_lines(lines: Lines) -> bool:
    """Tells whether every line is one text. The gaps of a line that goes on are as wide as its edge asks for."""
    *others, last = lines
    others = [line for line in others if not ends_at(line, RIGHT)]
    return all(is_text(line, FOOTER) for line in (*others, last))
