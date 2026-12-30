"""Reads the two boxes: a name, an address and labelled lines, which their sizes tell apart."""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.billsoft.v0001.claims import split_field
from deterministic_parser.schemas.invoice.billsoft.v0001.frame import (
    ADDRESS,
    BOX_GAP,
    BOX_LABEL,
    BUYER_LEFT,
    DETAIL,
    NAME,
    SELLER_LEFT,
    follows,
    starts_at,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import (
    BANK_ACCOUNT,
    BUYER,
    CLEAR_LABELS,
    EMAIL,
    SELLER,
    STATUS,
    TAX_NUMBER,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.values import leave_out_brackets, parse_code

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims, Field
    from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import Sheet

    # The fields of the data by their labels.
    Names = Mapping[Label, str]

# The distance between two lines depends on what they are, because each part of a box can be missing.
DISTANCES: Mapping[tuple[float, float], float] = MappingProxyType(
    {
        (BOX_LABEL, NAME): 12.85,
        (BOX_LABEL, ADDRESS): 11.25,
        (BOX_LABEL, DETAIL): 7.25,
        (NAME, NAME): 12,
        (NAME, ADDRESS): 15.9,
        (NAME, DETAIL): 12.25,
        (ADDRESS, ADDRESS): 10.9,
        (ADDRESS, DETAIL): 18.1,
        (DETAIL, DETAIL): 10.1,
    }
)
# In the order in which the layout prints them.
SELLER_FIELDS: Names = MappingProxyType(
    {TAX_NUMBER: "seller_tax_number", BANK_ACCOUNT: "bank_account", EMAIL: "seller_email"}
)
BUYER_FIELDS: Names = MappingProxyType({TAX_NUMBER: "buyer_tax_number"})
BANK = r"(?<= )\([^():]+\)$"
# Such as "EX 123 4567 89", the form of another country.
OTHER_FORM = "[A-Z]{2}(?: [0-9A-Z]*[0-9][0-9A-Z]*)+"
# No text has two of these forms, so they tell in any language which field it is.
FORMS: Mapping[Label, str] = MappingProxyType(
    {
        TAX_NUMBER: "[0-9]{8}-[0-9]-[0-9]{2}",
        BANK_ACCOUNT: "[0-9]{8}(?:-[0-9]{8}){1,2}",
        EMAIL: r"[^\s@:,;]+@[^\s@:,;]+[.][^\s@:,;]+",
    }
)


class Box(NamedTuple):
    """The lines of a box that stand where the next line of their size does."""

    label: Text
    names: Sequence[Text]
    address: Sequence[Text]
    fields: Sequence[Field]


def list_labels(sheet: Sheet) -> Iterator[Text]:
    """Lists the labels of both boxes, but not that of the e-mail address, which many languages share."""
    for box in _find_boxes(sheet):
        yield box.label
        for field in box.fields:
            if not _has_form(field.rest.text, EMAIL):
                yield field.label


def read_parties(claims: Claims, sheet: Sheet) -> None:
    """Reads both boxes. Their places tell which one is that of the seller."""
    seller, buyer = _find_boxes(sheet)
    if claims.label(seller.label, SELLER):
        read_free_text(claims.document, "seller_name", seller.names, clear=CLEAR_LABELS)
        read_free_text(claims.document, "seller_address", seller.address, clear=CLEAR_LABELS)
        STATUS.warn_about_lines(claims.document, [*seller.names, *seller.address])
        _read_fields(claims, seller.fields, SELLER_FIELDS)
    if claims.label(buyer.label, BUYER):
        read_free_text(claims.document, "buyer_name", buyer.names, clear=CLEAR_LABELS)
        read_free_text(claims.document, "buyer_address", buyer.address, clear=CLEAR_LABELS)
        STATUS.warn_about_lines(claims.document, [*buyer.names, *buyer.address])
        _read_fields(claims, buyer.fields, BUYER_FIELDS)


def _find_boxes(sheet: Sheet) -> tuple[Box, Box]:
    left = sheet.boxes.take_column(right=BOX_GAP).lines
    right = sheet.boxes.take_column(left=BOX_GAP).lines
    seller = _find_box(sheet.seller, left, SELLER_LEFT)
    return seller, _find_box(sheet.buyer, right, BUYER_LEFT)


def _find_box(label: Text, lines: Sequence[Text], edge: float) -> Box:
    """Sorts the lines by their sizes. A line that does not follow the one before is left out."""
    parts: dict[float, list[Text]] = {NAME: [], ADDRESS: [], DETAIL: []}
    above, above_size = label, BOX_LABEL
    for line in lines:
        sizes = [known for known in parts if starts_at(line, edge, known)]
        size = sizes[0] if sizes else 0
        distance = DISTANCES.get((above_size, size))
        if distance and follows(above, line, distance):
            parts[size].append(line)
            above, above_size = line, size
    fields = [field for field in map(split_field, parts[DETAIL]) if field]
    return Box(label, parts[NAME], parts[ADDRESS], fields)


def _read_fields(claims: Claims, fields: Sequence[Field], names: Names) -> None:
    """Reads the labelled lines that are in the order of the layout."""
    rest = list(names)
    for field in fields:
        label = _read_field(claims, field, rest, names)
        if label:
            place = rest.index(label)
            rest = rest[place + 1 :]
        else:
            _warn_about_number(claims, field.rest)


def _read_field(claims: Claims, field: Field, labels: Sequence[Label], names: Names) -> Label | None:
    """Reads a labelled line and returns its label, or nothing if nobody can tell what it is."""
    bank = field.rest.search(BANK)
    printed = field.rest.leave_out(bank) if bank else field.rest
    label = _identify(claims, field, printed.text, labels)
    # Only a bank stands in brackets behind its number.
    is_other = bank is not None and label != BANK_ACCOUNT
    if label is None or is_other:
        return None
    if not claims.label(field.label, label):
        return None
    data = claims.document.data
    data.read(names[label], printed)
    if bank:
        data.read("bank_name", bank, convert=leave_out_brackets)
        STATUS.warn_about_lines(claims.document, [bank])
    if not _has_form(printed.text, label):
        _warn_about_number(claims, printed)
    return label


def _warn_about_number(claims: Claims, printed: Text) -> None:
    """Warns about a number that has another form than the ones that are known, whether it is read or left over."""
    if printed.search("[0-9]"):
        message = f'"{printed.text}" does not have the usual form of a number at this place.'
        claims.document.warn("unusual_number", message, printed)


def _identify(claims: Claims, field: Field, printed: str, labels: Sequence[Label]) -> Label | None:
    """Finds out which field it is: by its label in a known language, and by its form in another one."""
    by_form = [label for label in FORMS if _has_form(printed, label)]
    if claims.is_foreign:
        possible = filter(labels.__contains__, by_form)
        return next(possible, None)
    # The form of another field contradicts the label, and so does any other text for an address with a sign in it.
    known = [label for label in labels if label.is_known(field.label.text)]
    label = known[0] if known else None
    if label in by_form:
        return label
    is_code = parse_code(printed) or re.fullmatch(OTHER_FORM, printed)
    return label if is_code and not by_form and label != EMAIL else None


def _has_form(printed: str, label: Label) -> bool:
    if label is BANK_ACCOUNT and is_valid_iban(printed):
        return True
    return re.fullmatch(FORMS[label], printed) is not None
