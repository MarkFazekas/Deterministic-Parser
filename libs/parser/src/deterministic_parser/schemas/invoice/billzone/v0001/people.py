"""Reads the boxes of the customer and of the details of the invoice, which stand beside each other.

In both, a label stands at the left and its value at the right, a little higher than the label.
"""

from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.billzone.v0001 import labels
from deterministic_parser.schemas.invoice.billzone.v0001.doubts import warn_about_form, warn_about_lines
from deterministic_parser.schemas.invoice.billzone.v0001.parsing import (
    parse_code,
    parse_company_number,
    parse_date,
    parse_vat_id,
)
from deterministic_parser.schemas.invoice.billzone.v0001.places import (
    BUYER,
    are_even,
    follows,
    is_between,
    is_near,
    is_text_from,
    is_text_to,
    take_block,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from datetime import date

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.places import Lines
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader

# The left edge of the second box.
BOX_EDGE = 318.8
CUSTOMER_LEFT = 22.5
CUSTOMER_RIGHT = 311.7
DETAILS_LEFT = 322.5
DETAILS_RIGHT = 572.5
# From the top of one line to the top of the next.
ROW = (12, 14.2)
LABEL_TO_NAME = (11.2, 13)
NAME_LINE = (12, 13.5)
NAME_TO_ADDRESS = (16, 17.6)
# How much higher a value stands than its label.
RAISED = (0.7, 2.1)


class Field(NamedTuple):
    """Where a value is stored, and what understands it."""

    name: str
    convert: Callable[[str], str | date | None]


CUSTOMER_FIELDS: Mapping[labels.Pair, Field] = MappingProxyType(
    {
        labels.TAX_NUMBER: Field("buyer_tax_number", parse_company_number),
        labels.VAT_ID: Field("buyer_vat_id", parse_vat_id),
        labels.CUSTOMER_CODE: Field("buyer_code", parse_code),
    }
)
DETAIL_FIELDS: Mapping[labels.Pair, Field] = MappingProxyType(
    {
        labels.INVOICE_NUMBER: Field("invoice_number", parse_code),
        labels.ISSUE_DATE: Field("issue_date", parse_date),
        labels.SUPPLY_DATE: Field("supply_date", parse_date),
        labels.DUE_DATE: Field("due_date", parse_date),
    }
)


class Row(NamedTuple):
    """A label with what stands behind it."""

    label: Text
    printed: Text
    pair: labels.Pair


class Box(NamedTuple):
    """The edges of the rows of a box, and its fields in the order of the layout."""

    left: float
    right: float
    fields: Mapping[labels.Pair, Field]


CUSTOMER = Box(CUSTOMER_LEFT, CUSTOMER_RIGHT, CUSTOMER_FIELDS)
DETAILS = Box(DETAILS_LEFT, DETAILS_RIGHT, DETAIL_FIELDS)


def read_boxes(reader: Reader, region: Text) -> None:
    """Reads both boxes."""
    left, right = region.cut_before(BOX_EDGE)
    if not left:
        return
    heading = left.lines[0].cells[0]
    if not reader.claim(heading, labels.CUSTOMER):
        return
    _read_customer(reader, left.within(top=heading.bottom).lines, heading)
    details = _find_rows(right.lines, DETAILS)
    if details and is_near(details[0].label.top, heading.top):
        _read_rows(reader, details, DETAILS)


def _read_customer(reader: Reader, lines: Lines, heading: Text) -> None:
    names = [line for line in lines if is_text_from(line, CUSTOMER.left, BUYER)]
    others = lines[len(names) :]
    texts = [line for line in others if is_text_from(line, CUSTOMER.left)]
    if not names or not texts:
        return
    # A line between them breaks the distances.
    is_next = follows(names[-1], texts[0], NAME_TO_ADDRESS)
    is_at_top = follows(heading, names[0], LABEL_TO_NAME)
    if not is_next or not is_at_top or not are_even(names, NAME_LINE):
        return
    address = take_block(texts, ROW)
    if not _read_texts(reader, names, address):
        return
    rows = _find_rows(others[len(address) :], CUSTOMER)
    labelled = [row.label for row in rows[:1]]
    if labelled and are_even([address[-1], *labelled], ROW):
        _read_rows(reader, rows, CUSTOMER)


def _read_texts(reader: Reader, names: Lines, address: Lines) -> bool:
    document, clear = reader.document, labels.CLEAR_LABELS
    has_name = read_free_text(document, "buyer_name", names, clear=clear)
    has_address = read_free_text(document, "buyer_address", address, clear=clear)
    warn_about_lines(document, [*names, *address])
    return has_name and has_address


def _read_rows(reader: Reader, rows: Sequence[Row], box: Box) -> None:
    for row in rows:
        name, convert = box.fields[row.pair]
        if reader.claim(row.label, row.pair):
            reader.document.data.read(name, row.printed, convert=convert)
            warn_about_form(reader.document, name, row.printed)


def _find_rows(lines: Lines, box: Box) -> list[Row]:
    """Finds the rows, which follow each other in the order of the layout, or none if anything else is among them.

    The engine does not always put a raised value and its label on one line, so each column is taken on its own.
    """
    cells = [cell for line in lines for cell in line.cells]
    printed = [cell for cell in cells if is_text_to(cell, box.right)]
    names = [cell for cell in cells if is_near(cell.left, box.left)]
    is_all = len(names) + len(printed) == len(cells)
    if len(names) != len(printed) or not is_all:
        return []
    rows: list[Row] = []
    left = list(box.fields)
    for row in map(partial(_make_row, left), names, printed, strict=True):
        if row is None or row.pair not in left:
            return []
        rows.append(row)
        left = left[left.index(row.pair) + 1 :]
    return rows if are_even(names, ROW) else []


def _make_row(pairs: Sequence[labels.Pair], label: Text, printed: Text) -> Row | None:
    known = [pair for pair in pairs if label.find_words(pair.first)]
    if not known or not is_between(label.top - printed.top, RAISED):
        return None
    return Row(label, printed, known[0])
