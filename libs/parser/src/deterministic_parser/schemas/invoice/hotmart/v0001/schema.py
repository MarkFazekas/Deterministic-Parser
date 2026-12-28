"""Reads the invoices that the sales platform Hotmart makes, whoever the seller is.

From top to bottom: the seller with a panel of numbers beside it, the buyer, a table that may continue on the next
pages, four totals, and small print.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.hotmart.v0001.below import find_below, read_below
from deterministic_parser.schemas.invoice.hotmart.v0001.frame import find_heading
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import LABELS, Language
from deterministic_parser.schemas.invoice.hotmart.v0001.model import HotmartData
from deterministic_parser.schemas.invoice.hotmart.v0001.panel import find_rows, read_panel
from deterministic_parser.schemas.invoice.hotmart.v0001.parties import find_labels, read_buyer, read_seller
from deterministic_parser.schemas.invoice.hotmart.v0001.parts import split_document
from deterministic_parser.schemas.invoice.hotmart.v0001.table import Table, read_header

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Reads the invoice. All parts are found first, because all labels together tell the language."""
    heading = find_heading(document.pages[0])
    if heading is None:
        message = "The title is not on the first page"
        raise SchemaError(message)
    frame = heading.frame
    parts = split_document(document, heading)
    rows = find_rows(heading, parts.beside)
    table = Table(frame, parts.header)
    below = find_below(document, table, parts.below)
    labels = [heading.title, *parts.header.cells, *below.labels]
    labels.extend(row.label for row in rows)
    labels.extend(find_labels(frame, parts.beside, parts.buyer))
    language = Language(document.is_foreign(labels))
    read_panel(document, heading, rows, language)
    read_seller(document, heading, parts.beside)
    read_buyer(document, frame, parts.buyer, language)
    read_header(document, parts.header, language)
    read_below(document, table, below, language)


SCHEMA = Schema(model=HotmartData, read=read, labels=LABELS)
