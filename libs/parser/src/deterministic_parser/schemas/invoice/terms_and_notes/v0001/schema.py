"""Reads the receipts that end with "Terms & Notes", which a program for web shops makes for many sellers.

From top to bottom: the title, the seller at the right edge, the buyer beside the number and the date of the receipt,
the items with a price, a quantity and a subtotal, the totals, and the terms. Everything but the totals can be missing.

All distances in the layout are fixed. So a text that comes between two parts moves the next one, or stands too near.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.amounts import find_mistakes
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.closing import read_terms
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.columns import claim_headers, find_headers
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.frame import TITLE_SIZE, Frame
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.header import find_header, read_header
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.items import read_items
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.labels import LABELS, SUBTOTAL
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.model import TermsAndNotesData
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.table import RowFinder
from deterministic_parser.schemas.invoice.terms_and_notes.v0001.totals import find_totals, read_totals

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.terms_and_notes.v0001.columns import Headers


def read(document: Document) -> None:
    """Finds the headers of the table, which are always there, and then reads what is above and below them."""
    lines = [line for page in document.pages for line in page.lines]
    title = lines[0]
    frame = Frame(title.right, title.size / TITLE_SIZE)
    headers = [found for line in lines if (found := find_headers(frame, line))]
    if not headers:
        message = "The table has no line with its headers"
        raise SchemaError(message)
    first = headers[0].line
    start = lines.index(first)
    header = find_header(frame, title, lines[1:start])
    read_header(document, frame, title, header)
    is_near = frame.is_near(first.top, header.find_table_top(frame))
    if first.page != title.page:
        is_near = frame.is_first(title, first)
    if is_near:
        _read_table(document, frame, headers, lines[start:])


def _read_table(document: Document, frame: Frame, headers: Sequence[Headers], lines: Sequence[Text]) -> None:
    """Reads the totals, the items and the terms."""
    subtotal = _find_subtotal(headers[-1], lines)
    totals = find_totals(frame, lines[subtotal:])
    finder = RowFinder(frame, headers, is_old=totals.is_old)
    rows = finder.find(lines[:subtotal])
    if not finder.ends_above(totals.first_line):
        return
    currency, amounts = read_totals(document, totals)
    if currency is None:
        return
    claim_headers(document, frame, headers)
    items = read_items(document, rows, currency)
    if len(amounts) == len(totals.rows):
        for mistake in find_mistakes(items, amounts, currency.decimals):
            document.warn("amounts_do_not_add_up", mistake)
    end = subtotal + len(totals.rows)
    read_terms(document, frame, totals.last_line, lines[end:])


def _find_subtotal(headers: Headers, lines: Sequence[Text]) -> int:
    """Returns the place of the subtotal, the first line below the last headers that starts with its label there."""
    start = lines.index(headers.line) + 1
    for place, line in enumerate(lines[start:], start=start):
        wording = line.find_words(SUBTOTAL)
        # An item can have the same word at the start of its name.
        is_in_names = line.left <= headers.name.right
        if wording and wording.left == line.left and not is_in_names:
            return place
    message = "The receipt has no subtotal below its items"
    raise SchemaError(message)


SCHEMA = Schema(model=TermsAndNotesData, read=read, labels=LABELS)
