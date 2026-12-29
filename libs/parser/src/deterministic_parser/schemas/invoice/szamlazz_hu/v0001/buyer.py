"""Reads the buyer: a large heading, and below it the name, the address and the tax number."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import Usual, read_free_text
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import (
    CERTAIN_TAX_NUMBER,
    TAX_NUMBERS,
    USUAL_TAX_NUMBER,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import (
    HEADING,
    LEFT,
    follows,
    is_single_block,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import BUYER, CLEAR_LABELS, STATUS, TAX_NUMBER
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Form, find_some_label

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader

WIDTH = 292
HEADING_TO_NAME = 17.7
LINE = 14.1
TAX_ENTRY = Form(TAX_NUMBER, TAX_NUMBERS, WIDTH, certain=CERTAIN_TAX_NUMBER)
# Some addresses have the tax number in them, and it stands below them too.
USUAL = Usual(labels=(TAX_NUMBER,))


def read_buyer(reader: Reader, lines: Lines) -> None:
    """Reads all lines of the left column between the number of the document and the table, or leaves them."""
    if not lines:
        return
    heading, *block = lines
    if not is_text(heading, HEADING) or not starts_at(heading, LEFT):
        return
    if block and not follows(heading, block[0], HEADING_TO_NAME):
        return
    if not is_single_block(block, LEFT, [LINE]):
        return
    address, tax_number = reader.split_last(block, TAX_ENTRY)
    has_other_label = reader.is_foreign and any(map(find_some_label, address))
    if has_other_label or not reader.claim(heading, BUYER):
        return
    if read_free_text(reader.document, "buyer", address, clear=CLEAR_LABELS, usual=USUAL):
        STATUS.warn_about_lines(reader.document, address)
        reader.read_entry("buyer_tax_number", tax_number, TAX_NUMBER, USUAL_TAX_NUMBER)
