"""Reads what is above the details: the seller beside its address, the title and the paid amount."""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import join_amount, parse_paid
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import SMALL_SIZE, TITLE_SIZE
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.labels import (
    AMOUNT_PAID,
    TAX_NUMBER,
    TITLE,
    has_any_label,
    has_label,
    warn_about_labels,
)
from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.wrapping import is_wrapped

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.amounts import Paid
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.frame import Frame, Lines
    from deterministic_parser.schemas.invoice.purchase_confirmed.v0001.parts import Parts

# All lengths are in points at the usual scale.
# From the left edge to the seller; there is space for a logo.
SELLER_START = 45
# The address is in the last third of the width.
ADDRESS_START = 2 / 3
HEADER_LINE = 15
# The header is at least as high as the logo, and a shorter text about the seller stands in the middle of that.
LOGO_HEIGHT = 36
HEADER_TO_LABEL = 36.75
# From the label to the paid amount, which depends on the font.
LABEL_TO_AMOUNT = (20.2, 21.4)
AMOUNT_LINE = 22.5
AMOUNT_WIDTH = 141


def read_header(document: Document, parts: Parts) -> None:
    """Reads the seller and its address, if every line is where one of them must be."""
    frame = parts.frame
    middle = frame.place(ADDRESS_START)
    pairs = [line.cut_before(middle) for line in parts.header]
    seller = [left for left, _ in pairs if left]
    address = [right for _, right in pairs if right]
    start = frame.left + SELLER_START * frame.unit
    is_aligned = frame.start_at(seller, start)
    if not is_aligned or not _fits(parts, seller, address):
        return
    if not any(map(has_label, seller)):
        document.data.read("seller", *seller)
        warn_about_labels(document, *seller)
    _read_address(document, frame, address)


def read_paid(document: Document, parts: Parts) -> Paid | None:
    """Reads the title and the paid amount, which says what the currency is."""
    frame, title = parts.frame, parts.title
    document.label(title, TITLE)
    lines = [line.leave_out(title) for line in parts.paid]
    amounts = [line for line in lines if line]
    if not amounts or not _is_at_its_place(parts, amounts):
        return None
    paid = parse_paid(join_amount(frame, amounts, AMOUNT_WIDTH))
    if paid and document.label(parts.amount_label, AMOUNT_PAID):
        document.data.read("amount_paid", *amounts, convert=lambda _: paid.amount)
        document.data.derive("currency", paid.currency.code)
        document.data.derive("kind", "receipt")
    return paid


def _is_at_its_place(parts: Parts, amounts: Lines) -> bool:
    """Tells whether the lines of the paid amount are one text below its label and beside the title."""
    frame, label, first = parts.frame, parts.amount_label, amounts[0]
    start = min(line.left for line in amounts)
    if start <= parts.title.right or not frame.is_text(label, SMALL_SIZE):
        return False
    if not frame.are_columns(TITLE_SIZE, AMOUNT_LINE, amounts):
        return False
    is_near = frame.follows(label, first, *LABEL_TO_AMOUNT)
    return is_near and frame.end_at(amounts, first.right)


def _fits(parts: Parts, seller: Lines, address: Lines) -> bool:
    """Tells whether the header is as high as its lines, so that no other text stands above or below them."""
    frame, below = parts.frame, parts.amount_label
    is_aligned = frame.end_at(address, frame.right)
    if not is_aligned or not frame.are_columns(SMALL_SIZE, HEADER_LINE, seller, address):
        return False
    seller_height = len(seller) * HEADER_LINE
    address_height = len(address) * HEADER_LINE
    distance = max(seller_height, address_height, LOGO_HEIGHT) + HEADER_TO_LABEL
    seller_distance = distance - max(LOGO_HEIGHT - seller_height, 0) / 2
    if seller and not frame.follows(seller[0], below, seller_distance):
        return False
    return not address or frame.follows(address[0], below, distance)


def _read_address(document: Document, frame: Frame, lines: Lines) -> None:
    """Reads the address, and the tax number, which is always the last."""
    splits = [document.split_label(line, TAX_NUMBER) for line in lines]
    starts = [index for index, split in enumerate(splits) if split]
    start = starts[0] if starts else len(lines)
    address = lines[:start]
    if not any(map(has_label, address)):
        document.data.read("seller_address", *address)
        warn_about_labels(document, *address)
    split = splits[start] if starts else None
    if split and split.rest is not None:
        _read_tax_number(document, frame, split.wording, lines[start:], split.rest)


def _read_tax_number(document: Document, frame: Frame, label: Text, lines: Lines, beside: Text) -> None:
    """Reads the tax number, which goes on in the next lines only if it has no space in its own."""
    others = lines[1:]
    width = frame.width * (1 - ADDRESS_START)
    printed = [beside, *others] if beside else others
    pairs = pairwise(lines)
    are_wrapped = all(is_wrapped(frame, *pair, width) for pair in pairs)
    if printed and are_wrapped and not any(map(has_any_label, printed)):
        document.label(label, TAX_NUMBER)
        document.data.read("seller_tax_number", *printed)
