"""Reads the two boxes: a name, an address and labelled lines below a gap."""

import re
from functools import partial
from itertools import pairwise, takewhile
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.innvoice.v0001.frame import LEFT, NAME, follows, is_at_height, starts_at
from deterministic_parser.schemas.invoice.innvoice.v0001.labels import (
    BANK_ACCOUNT,
    CLEAR_LABELS,
    EU_TAX_NUMBER,
    STATUS,
    TAX_NUMBER,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import Top

BUYER_LEFT = 310.1
FIRST_TOP = 129.3
NEXT_NAME = 12.8
TO_ADDRESS = 11.6
NEXT_LINE = 11.25
TO_FIELDS = 22.2

# No text has two of these forms, so they tell in any language which field it is.
FORMS: Mapping[Label, str] = MappingProxyType(
    {
        TAX_NUMBER: "[0-9]{8}-[0-9]-[0-9]{2}",
        EU_TAX_NUMBER: "[A-Z]{2}[0-9]{8}",
        BANK_ACCOUNT: "[A-Z]{2}[0-9]{2} [0-9]{8}-[0-9]{8}-[0-9]{8}",
    }
)
# Such as "EX 123 456 789", the form of another country. Each part but the first one has a digit.
OTHER_FORM = "(?:[A-Z]{2,3} )?[0-9A-Z./-]*[0-9][0-9A-Z./-]*(?: [0-9A-Z./-]*[0-9][0-9A-Z./-]*)*"
# Seven digits or more, also in groups, as in "Phone 12 345 678". Those of a street and a postal code are shorter.
LONG_NUMBER = "[0-9](?:[ ./-]?[0-9]){6}"
# In the order in which the layout prints them. No buyer has the others.
SELLER_FIELDS = (TAX_NUMBER, EU_TAX_NUMBER, BANK_ACCOUNT)
BUYER_FIELDS = (TAX_NUMBER,)
SELLER_NAMES: Mapping[Label, str] = MappingProxyType(
    {TAX_NUMBER: "seller_tax_number", EU_TAX_NUMBER: "seller_eu_tax_number", BANK_ACCOUNT: "bank_account"}
)
BUYER_NAMES: Mapping[Label, str] = MappingProxyType({TAX_NUMBER: "buyer_tax_number"})


class Field(NamedTuple):
    """A label with a colon, and what stands behind it on the same line."""

    label: Text
    rest: Text


class Box(NamedTuple):
    """The lines of a box that stand where the next line of their kind does."""

    names: Sequence[Text]
    address: Sequence[Text]
    fields: Sequence[Field]


def list_labels(top: Top) -> Iterator[Text]:
    """Lists the labels of both boxes."""
    for box in _find_boxes(top):
        yield from (field.label for field in box.fields)


def read_parties(claims: Claims, top: Top) -> None:
    """Reads both boxes. Their places tell which one is that of the seller."""
    seller, buyer = _find_boxes(top)
    _read_box(claims, seller, "seller", SELLER_NAMES)
    _read_box(claims, buyer, "buyer", BUYER_NAMES)


def _find_boxes(top: Top) -> tuple[Box, Box]:
    return _find_box(top.seller, LEFT), _find_box(top.buyer, BUYER_LEFT)


def _find_box(lines: Sequence[Text], left: float) -> Box:
    """Sorts the lines by their size and their distances, up to the first one that does not follow."""
    is_name = partial(starts_at, left=left, size=NAME)
    names = list(takewhile(is_name, lines))
    if not names or not is_at_height(names[0], FIRST_TOP):
        return Box((), (), ())
    are_close = [follows(*pair, NEXT_NAME) for pair in pairwise(names)]
    if not all(are_close):
        return Box((), (), ())
    rest = lines[len(names) :]
    address = _take(rest, left, names[-1], TO_ADDRESS)
    fields: Sequence[Text] = ()
    if address:
        rest = rest[len(address) :]
        fields = _take(rest, left, address[-1], TO_FIELDS)
    split = map(_split_field, fields)
    return Box(names, address, list(filter(None, split)))


def _take(lines: Sequence[Text], left: float, above: Text, distance: float) -> Sequence[Text]:
    """Takes the small lines of one part. The distance is that from the line above to the first one."""
    taken: list[Text] = []
    for line in lines:
        if not starts_at(line, left) or not follows(above, line, distance):
            break
        taken.append(line)
        above, distance = line, NEXT_LINE
    return taken


def _split_field(line: Text) -> Field | None:
    """Splits a line behind its first colon, if there are only words before it and something behind it.

    It needs no known label, because the labels tell the language only after they are found. That is why
    `document.split_label` does not fit. The form of the value tells whether there is more behind the label.
    """
    label = line.search("^[^:0-9]+:")
    rest = line.leave_out(label) if label else None
    return Field(label, rest) if label and rest else None


def _read_box(claims: Claims, box: Box, party: str, names: Mapping[Label, str]) -> None:
    _read_lines(claims, f"{party}_name", box.names)
    _read_lines(claims, f"{party}_address", box.address)
    rest = list(names)
    for field in box.fields:
        label = _identify(claims, field, rest)
        if label and claims.label(field.label, label):
            claims.document.data.read(names[label], field.rest)
            # They are in the order of the layout.
            rest = rest[rest.index(label) + 1 :]
        if label is None or not _has_form(field.rest.text, label):
            _warn_about_number(claims, field.rest)


def _read_lines(claims: Claims, name: str, lines: Sequence[Text]) -> None:
    if lines and read_free_text(claims.document, name, lines, clear=CLEAR_LABELS):
        STATUS.warn_about_lines(claims.document, lines)
        for line in lines:
            if line.search(LONG_NUMBER):
                _warn_about_number(claims, line)


def _identify(claims: Claims, field: Field, labels: Sequence[Label]) -> Label | None:
    """Finds out which field it is: by its label in a known language, and by its form in another one."""
    printed = field.rest.text
    by_form = [label for label in FORMS if _has_form(printed, label)]
    if claims.is_foreign:
        return next((label for label in labels if label in by_form), None)
    for label in labels:
        if label.is_known(field.label.text):
            # The form of another field contradicts the label.
            is_other_form = not by_form and re.fullmatch(OTHER_FORM, printed)
            return label if is_other_form or label in by_form else None
    return None


def _has_form(printed: str, label: Label) -> bool:
    return re.fullmatch(FORMS[label], printed) is not None


def _warn_about_number(claims: Claims, printed: Text) -> None:
    """Warns about a number that has another form than the known ones, whether it is read or left over."""
    if printed.search("[0-9]"):
        message = f'"{printed.text}" does not have the usual form of a number at this place.'
        claims.document.warn("unusual_number", message, printed)
