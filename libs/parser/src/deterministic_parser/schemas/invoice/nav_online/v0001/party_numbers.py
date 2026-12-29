"""Finds and reads the numbers of the seller and the buyer: that for the taxes, the bank account and others."""

import re
from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Field, split_field
from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    NEXT_LINE,
    NEXT_ROW,
    follows,
    is_left,
    is_right,
    is_same,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import (
    BANK_ACCOUNT,
    REGISTRATION,
    TAX_NUMBER,
    VAT_NUMBER,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.values import parse_code

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims

# The right edge of the number beside the tax number, in the earlier design.
BESIDE_RIGHT = 345.9
# The number beside the registration number starts to the right of this. The place depends on the length of both.
BESIDE_LEFT = 180


def _is_bank_account(text: str) -> bool:
    return is_valid_iban(text) or re.fullmatch("[0-9]{8}(?:-[0-9]{8}){1,2}", text) is not None


# The forms of the numbers, in the order in which the layout prints them. No text has two of the forms, so they tell in
# any language which number it is.
FORMS: Mapping[Label, Callable[[str], object]] = MappingProxyType(
    {
        TAX_NUMBER: partial(re.fullmatch, "[0-9]{8}-[0-9]-[0-9]{2}"),
        REGISTRATION: partial(re.fullmatch, "[0-9]{8}"),
        VAT_NUMBER: partial(re.fullmatch, "[A-Z]{2}[0-9]{8}"),
        BANK_ACCOUNT: _is_bank_account,
    }
)


class NumberRow(NamedTuple):
    """The numbers that stand side by side, and the last line of the row."""

    numbers: Sequence[Field]
    last_line: Text


def find_rows(above: Text, lines: Sequence[Text], left: float) -> Iterator[NumberRow]:
    """Finds the rows below a line, up to the first line that is none."""
    while lines and follows(above, lines[0], NEXT_ROW):
        # A number is on the next line if nothing stands behind its label.
        count = 2 if lines[0].search(":$") else 1
        row = lines[:count]
        split = _split_line if count == 1 else _split_two_lines
        numbers = split(row, left)
        if not numbers:
            return
        above = row[-1]
        yield NumberRow(numbers, above)
        lines = lines[count:]


def read_numbers(claims: Claims, numbers: Sequence[Field], names: Mapping[Label, str]) -> None:
    """Reads the numbers that are in the order of the layout."""
    labels = list(names)
    for number in numbers:
        label = _identify(claims, number, labels)
        if label and claims.label(number.label, label):
            claims.document.data.read(names[label], number.rest)
            _check_form(claims, number.rest, label)
            labels = labels[labels.index(label) + 1 :]


def _check_form(claims: Claims, number: Text, label: Label) -> None:
    """Warns if only the label tells which number it is. A digit too many could touch it."""
    if not FORMS[label](number.text):
        message = f'"{number.text}" does not have the usual form of this number: {label.role}.'
        claims.document.warn("unusual_number", message, number)


def _split_line(lines: Sequence[Text], left: float) -> Sequence[Field]:
    """Splits a line with a label and its number, and in the earlier design another two at the right."""
    cells = lines[0].cells
    are_in_place = [is_left(cells[0], left)]
    are_in_place += [is_right(cell, BESIDE_RIGHT) for cell in cells[1:]]
    return _split_all(cells) if all(are_in_place) else ()


def _split_two_lines(lines: Sequence[Text], left: float) -> Sequence[Field]:
    """Splits a label with its number below it. Another label with its number can stand to the left of the number."""
    heading, below = lines
    empty = split_field(heading)
    *others, printed = below.cells
    if empty is None or not follows(heading, below, NEXT_LINE):
        return ()
    # In the only column, or in the right one of two.
    is_alone = is_same(heading.left, left) and not others
    first = below.cells[0]
    # The registration number to its left can be missing.
    is_at_edge = is_left(first, left) or not others
    is_beside = is_at_edge and heading.left > BESIDE_LEFT
    is_below = is_left(printed, heading.left)
    if is_below and (is_alone or is_beside):
        return (*_split_all(others), Field(empty.label, printed))
    return ()


def _split_all(cells: Sequence[Text]) -> Sequence[Field]:
    """Splits every cell, or none of them if one has no label or nothing behind it."""
    found = [split_field(cell) for cell in cells]
    fields = [field for field in found if field and field.rest]
    return fields if len(fields) == len(cells) else ()


def _identify(claims: Claims, number: Field, labels: Sequence[Label]) -> Label | None:
    """Finds out which number it is: by its label in a known language, and by its form in another one."""
    printed = number.rest.text
    if not number.rest.is_single or parse_code(printed) is None:
        return None
    by_form = [label for label, has_form in FORMS.items() if has_form(printed)]
    by_wording = [label for label in labels if label.is_known(number.label.text)]
    # In a known language, the form of another number contradicts the label.
    known = [label for label in by_wording if label in by_form or not by_form]
    found = by_form if claims.is_foreign else known
    return next((label for label in found if label in labels), None)
