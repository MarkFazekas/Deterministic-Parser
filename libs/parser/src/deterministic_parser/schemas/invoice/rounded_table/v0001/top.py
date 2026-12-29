"""Reads what is above the table: the title, and three columns that stand side by side.

The columns are centred on the same line, and the highest one says where the table starts. So a line that does not belong
to a column moves its middle away from where the table says that it is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.rounded_table.v0001.details import read_details
from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import (
    LINE_TOLERANCE,
    end_at,
    follows,
    is_block,
    is_near,
    is_text,
    start_at,
)
from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import (
    CREDIT_INVOICE,
    INVOICE,
    INVOICE_NUMBER,
    ORIGINAL_INVOICE,
    SHIP_TO,
)
from deterministic_parser.schemas.invoice.rounded_table.v0001.parties import BUYER, RECIPIENT

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.rounded_table.v0001.frame import Lines

LEFT = 37.5
TITLE_SIZE = 37.5
TITLE_TOP = 78.6
KINDS = ((INVOICE, "invoice"), (CREDIT_INVOICE, "credit note"))
CREDIT_NOTE = "credit note"
# Between the title and the columns.
TITLE_END = 135
FIRST_LINE = 151.6
LINE = 15.25
# From the top of the last line of the highest column to the top of the headers of the table.
COLUMNS_TO_TABLE = 51
# The details of the order stand a little higher than the middle.
DETAILS_ABOVE = 3
DETAILS_LEFT = 364.5
DETAILS_RIGHT = 555.2
HEADING_SIZE = 13.5
HEADING_TO_NAME = 25


def read_top(document: Document, header: Text) -> str | None:
    """Reads everything above the table, and returns the kind of the document."""
    above = document.pages[0].within(bottom=header.top)
    kind = _read_title(document, above.within(bottom=TITLE_END))
    columns = above.within(top=TITLE_END)
    # The table is as far below the middle as the highest column is long.
    middle = (FIRST_LINE + header.top - COLUMNS_TO_TABLE) / 2
    buyer = columns.take_column_lines(left=BUYER.left, right=BUYER.right)
    if _is_in_the_middle(buyer, middle) and is_block(buyer, LINE):
        BUYER.read(document, columns, buyer)
    recipient = columns.take_column_lines(left=RECIPIENT.left, right=RECIPIENT.right)
    if _is_in_the_middle(recipient, middle):
        _read_recipient(document, columns, recipient)
    _read_right(document, columns, middle - DETAILS_ABOVE, is_credit=kind == CREDIT_NOTE)
    return kind


def _read_right(document: Document, columns: Text, middle: float, *, is_credit: bool) -> None:
    """Reads the details of the order, one of which only a credit invoice has."""
    lines = columns.take_column_lines(left=DETAILS_LEFT, right=DETAILS_RIGHT)
    is_clear = is_block(lines, LINE) and end_at(lines, DETAILS_RIGHT)
    found: Mapping[Label, str] = {}
    if is_clear and _is_in_the_middle(lines, middle):
        found = read_details(document, lines, is_credit=is_credit)
    if is_credit and ORIGINAL_INVOICE not in found:
        message = "This is a credit invoice, but it does not say to which invoice it belongs."
        document.warn("original_invoice_missing", message)
    if is_credit and found.get(ORIGINAL_INVOICE) == found.get(INVOICE_NUMBER, ""):
        message = "This credit invoice names its own number as that of the invoice to which it belongs."
        document.warn("original_invoice_doubtful", message)


def _read_title(document: Document, region: Text) -> str | None:
    """Reads the title, which must be known, because only it tells the kind of the document."""
    title = next(iter(region.lines), None)
    if title is None or not is_text(title, TITLE_SIZE):
        return None
    is_in_place = is_near(title.top, TITLE_TOP) and is_near(title.left, LEFT)
    if not is_in_place:
        return None
    for label, kind in KINDS:
        if document.label(title, label):
            document.data.derive("kind", kind)
            return kind
    return None


def _is_in_the_middle(lines: Lines, middle: float) -> bool:
    if not lines:
        return False
    both = lines[0].top + lines[-1].top
    return is_near(both / 2, middle, LINE_TOLERANCE)


def _read_recipient(document: Document, columns: Text, lines: Lines) -> None:
    heading, *others = lines
    if not others or not follows(heading, others[0], HEADING_TO_NAME):
        return
    is_heading = is_text(heading, HEADING_SIZE) and start_at(lines, RECIPIENT.left)
    is_clear = is_heading and is_block(others, LINE)
    if is_clear and document.label(heading, SHIP_TO):
        RECIPIENT.read(document, columns, others)
