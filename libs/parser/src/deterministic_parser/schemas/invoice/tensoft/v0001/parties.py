"""Reads the two boxes: a name, an address and lines with a label."""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.tensoft.v0001.boxes import split_field
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import (
    BANK_ACCOUNT,
    BUYER,
    EMAIL,
    IBAN,
    PHONE,
    SELLER,
    STATUS,
    TAX_NUMBER,
    WEBSITE,
)
from deterministic_parser.schemas.invoice.tensoft.v0001.values import parse_code

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.tensoft.v0001.boxes import Box, Boxes, Field
    from deterministic_parser.schemas.invoice.tensoft.v0001.claims import Claims

# No text has two of these forms if the first one counts, so they tell in any language which field it is.
FORMS: Mapping[Label, str] = MappingProxyType(
    {
        TAX_NUMBER: "[0-9]{8}-[0-9]-[0-9]{2}",
        BANK_ACCOUNT: "[0-9]{8}(?:-[0-9]{8}){1,2}",
        IBAN: "[A-Z]{2}-?[0-9]{2}(?:-[0-9]{8}){2,3}",
        EMAIL: r"[^\s@:]+@[\w-]+(?:[.][\w-]+)+",
        WEBSITE: r"(?:https?://)?[\w-]+(?:[.][\w-]+)*[.][a-z]{2,}(?:/\S*)?",
        PHONE: r"[+]?[0-9]+(?:[ /-][0-9]+|[ /-]?[(][0-9]+[)][ /-]?[0-9]+)*",
    }
)
# Such as "EX 123 456 789", the form of another country. Each part but the first one has a digit.
OTHER_FORM = "(?:[A-Z]{2,3} )?[0-9A-Z./-]*[0-9][0-9A-Z./-]*(?: [0-9A-Z./-]*[0-9][0-9A-Z./-]*)*"
# These can have it, with a warning.
WITH_OTHER_FORM = frozenset((TAX_NUMBER, BANK_ACCOUNT, IBAN))
CONTACTS: Mapping[Label, str] = MappingProxyType(
    {
        PHONE: "seller_phone",
        BANK_ACCOUNT: "bank_account",
        IBAN: "iban",
        EMAIL: "seller_email",
        WEBSITE: "seller_website",
    }
)
# These have no spaces, so a line break in one is always inside a word.
BREAKABLE = frozenset((EMAIL, WEBSITE))
# Seven digits or more, also in groups, as in "Phone 12 345 678". Those of a street and a postal code are shorter.
LONG_NUMBER = "[0-9](?:[ ./-]?[0-9]){6}"
# Between the name and the number of the customer are two spaces, and one between two words. As a part of the size.
WIDE_GAP = 0.42


def read_parties(claims: Claims, boxes: Boxes) -> None:
    """Reads both boxes."""
    if claims.label_all(boxes.labels, (SELLER, BUYER)):
        _read_seller(claims, boxes.seller)
        _read_buyer(claims, boxes.buyer)


def _read_seller(claims: Claims, box: Box) -> None:
    _read_lines(claims, "seller_name", box.names)
    _read_address(claims, box, "seller")
    names = dict(CONTACTS)
    for field in box.contacts:
        label = _identify(claims, field, tuple(names))
        if label:
            _read_field(claims, field, label, names.pop(label))


def _read_buyer(claims: Claims, box: Box) -> None:
    """Reads the box of the buyer, in which only the name can have a number behind it."""
    if box.names:
        *others, last = box.names
        name, number = _split_number(last)
        names = [line for line in (*others, name) if line]
        # Without a name, or with other brackets that can be the number, nothing is certain.
        if names and not any(map(_has_wide_brackets, names)):
            _read_lines(claims, "buyer_name", names)
            _warn_about_brackets(claims, names[-1:])
            _read_number(claims, number, is_alone=not name)
    _read_address(claims, box, "buyer")


def _read_number(claims: Claims, number: Text | None, *, is_alone: bool) -> None:
    """Reads the number of the customer, with a warning if it stands on a line of its own.

    `boxes.py` takes a second line only if the first one had no room for it.
    """
    claims.document.data.read("buyer_number", number, convert=_parse_brackets)
    if number and is_alone and _parse_brackets(number.text):
        message = f'"{number.text}" is read as the number of the customer, but it can be a part of the name.'
        claims.document.warn("ambiguous_number", message, number)


def _split_number(line: Text) -> tuple[Text, Text | None]:
    """Splits the last line of a name before brackets at its end, if two spaces stand before them.

    Brackets on a line of their own can be a part of the name too, because a line break hides the spaces.
    """
    brackets = line.search(r"\([^()]*\)$")
    if brackets is None:
        return line, None
    name = line.leave_out(brackets)
    is_apart = not name or _is_wide(name, brackets)
    return (name, brackets) if is_apart else (line, None)


def _parse_brackets(text: str) -> str | None:
    return parse_code(text[1:-1])


def _is_wide(before: Text, after: Text) -> bool:
    return after.left - before.right > WIDE_GAP * after.size


def _has_wide_brackets(line: Text) -> bool:
    """Tells whether two spaces stand before the first bracket that is still in a name."""
    rest = line.search(r"\(.*$")
    if rest is None:
        return False
    before = line.leave_out(rest)
    return bool(before) and _is_wide(before, rest)


def _warn_about_brackets(claims: Claims, lines: Sequence[Text]) -> None:
    for line in lines:
        if line.search(r"\([^()]*[0-9][^()]*\)$"):
            message = f'The number at the end of "{line.text}" is read as a part of the name, because only one space stands before it.'
            claims.document.warn("ambiguous_number", message, line)


def _read_address(claims: Claims, box: Box, party: str) -> None:
    """Reads the address and the tax number below it."""
    address = list(box.address)
    if box.tax:
        field = split_field(box.tax)
        label = _identify(claims, field, (TAX_NUMBER,))
        if label:
            _read_field(claims, field, label, f"{party}_tax_number")
        elif not box.is_tax_apart and address:
            address.append(box.tax)
    _read_lines(claims, f"{party}_address", address)


def _read_lines(claims: Claims, name: str, lines: Sequence[Text]) -> None:
    if claims.read_text(name, lines):
        STATUS.warn_about_lines(claims.document, lines)
        for line in lines:
            if line.search(LONG_NUMBER):
                _warn_about_number(claims, line)


def _identify(claims: Claims, field: Field, labels: Sequence[Label]) -> Label | None:
    """Finds out which field it is: by its label in a known language, and by its form in another one."""
    by_form = _find_form(field)
    if len(field.parts) > 1 and by_form not in BREAKABLE:
        return None
    if claims.is_foreign:
        return by_form if by_form in labels else None
    known = _find_wording(field.label.text, labels)
    if by_form is None and known in WITH_OTHER_FORM:
        return known if re.fullmatch(OTHER_FORM, _join(field)) else None
    # The form of another field contradicts the label.
    return known if known == by_form else None


def _find_wording(printed: str, labels: Sequence[Label]) -> Label | None:
    known = (label for label in labels if label.is_known(printed))
    return next(known, None)


def _find_form(field: Field) -> Label | None:
    printed = _join(field)
    for label, form in FORMS.items():
        if re.fullmatch(form, printed):
            return label
    return None


def _join(field: Field) -> str:
    """Joins a value, which has a line break only inside a word."""
    return "".join(part.text for part in field.parts)


def _read_field(claims: Claims, field: Field, label: Label, name: str) -> None:
    if not claims.label(field.label, label):
        return
    data, joined = claims.document.data, _join(field)
    data.read(name, *field.parts, convert=lambda _: joined)
    if _find_form(field) != label:
        _warn_about_number(claims, field.parts[0])


def _warn_about_number(claims: Claims, printed: Text) -> None:
    message = f'"{printed.text}" does not have the usual form of a number at this place.'
    claims.document.warn("unusual_number", message, printed)
