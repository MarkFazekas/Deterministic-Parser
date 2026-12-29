"""Reads the erasure codes and the identifiers of the products, each below a heading.

A heading stands a little further right than the lines below it.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import labels
from deterministic_parser.schemas.invoice.alza.v0001.codes import NOT_DATE, convert
from deterministic_parser.schemas.invoice.alza.v0001.frame import LEFT, follows, is_near, is_text, is_text_from
from deterministic_parser.schemas.invoice.alza.v0001.places import Place
from deterministic_parser.schemas.invoice.alza.v0001.reader import has_label

if TYPE_CHECKING:
    from collections.abc import Callable

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader

HEADING_LEFT = 16.3
HEADING_TOLERANCE = 0.2
# From the place of the sentence about the payment, and from the last line of a block.
PAYMENT_TO_HEADING = 32.4
BLOCK_TO_HEADING = 31.3
FIRST_ROW = (10.5, 11.3)
ROW = (13.5, 14.3)
CODE_LEFT = 137.2
ERASURE_CELLS = 2
ERASURE_CODE = convert(rf"{NOT_DATE}[\w-]{{4,}}")
IDENTIFIER = r"^[^\s:]+: \S"


class Kind(NamedTuple):
    """One of the two kinds of blocks."""

    heading: Label
    is_row: Callable[[Text], bool]
    read_rows: Callable[[Reader, Lines], None]


def read_blocks(reader: Reader, lines: Lines, payment: Place) -> tuple[Text | None, Lines]:
    """Reads the blocks that are there, and returns the last line of them and all lines below."""
    place = payment.moved(PAYMENT_TO_HEADING)
    last = None
    for kind in KINDS:
        block = _take_block(lines)
        rows = block[1:]
        are_rows = bool(rows) and all(map(kind.is_row, rows))
        if not are_rows or not place.fits(block):
            continue
        if reader.claim(block[0], kind.heading):
            kind.read_rows(reader, rows)
        last = rows[-1]
        lines = lines[len(block) :]
        place = Place.below(last, BLOCK_TO_HEADING)
    return last, lines


def _take_block(lines: Lines) -> Lines:
    """Takes a heading and the lines that follow it."""
    if not lines or not _is_heading(lines[0]):
        return ()
    block = [lines[0]]
    span = FIRST_ROW
    for line in lines[1:]:
        is_row = is_near(line.left, LEFT, HEADING_TOLERANCE)
        if not is_row or not follows(block[-1], line, span):
            break
        block.append(line)
        span = ROW
    return block


def _is_heading(line: Text) -> bool:
    return is_text(line) and is_near(line.left, HEADING_LEFT, HEADING_TOLERANCE)


def _is_erasure(line: Text) -> bool:
    if len(line.cells) != ERASURE_CELLS:
        return False
    product, code = line.cells
    is_product = is_text_from(product, LEFT) and product.text.endswith(":")
    return is_product and is_text_from(code, CODE_LEFT) and ERASURE_CODE(code.text) is not None


def _is_identifier(line: Text) -> bool:
    return is_text_from(line, LEFT) and line.search(IDENTIFIER) is not None


def _read_erasures(reader: Reader, rows: Lines) -> None:
    for row in rows:
        product, code = row.cells
        if not has_label([product], labels.CLEAR_LABELS):
            fields = reader.document.data.add_row("erasure_codes")
            fields.read("product", product, convert=_drop_colon)
            fields.read("code", code, convert=ERASURE_CODE)


def _read_identifiers(reader: Reader, rows: Lines) -> None:
    if not has_label(rows, labels.CLEAR_LABELS):
        reader.document.data.read("product_identifiers", *rows)


def _drop_colon(text: str) -> str:
    return text.removesuffix(":")


# In the order in which they are printed.
KINDS = (
    Kind(labels.ERASURE_CODES, _is_erasure, _read_erasures),
    Kind(labels.IDENTIFIERS, _is_identifier, _read_identifiers),
)
