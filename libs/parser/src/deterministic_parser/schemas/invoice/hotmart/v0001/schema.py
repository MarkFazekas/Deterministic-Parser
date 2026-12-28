"""Reads the invoices that the sales platform Hotmart makes, whoever the seller is.

From top to bottom: the seller with a panel of numbers beside it, the buyer, a table that may continue on the next
pages, four totals, and small print.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.invoice.hotmart.v0001.below import read_below
from deterministic_parser.schemas.invoice.hotmart.v0001.frame import find_heading
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.hotmart.v0001.model import HotmartData
from deterministic_parser.schemas.invoice.hotmart.v0001.panel import read_panel
from deterministic_parser.schemas.invoice.hotmart.v0001.parties import read_buyer, read_seller
from deterministic_parser.schemas.invoice.hotmart.v0001.parts import split_document
from deterministic_parser.schemas.invoice.hotmart.v0001.table import read_header

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Reads the invoice.

    Rows can be missing or have another meaning, so in an unknown language nobody knows which ones are there. Therefore
    the labels have to be known.
    """
    heading = find_heading(document.pages[0])
    if heading is None:
        message = "The title is not on the first page"
        raise SchemaError(message)
    parts = split_document(document, heading)
    read_panel(document, heading, parts.beside)
    read_seller(document, heading, parts.beside)
    read_buyer(document, heading.frame, parts.buyer)
    read_header(document, parts.header)
    read_below(document, heading.frame, parts.header, parts.below)


SCHEMA = Schema(model=HotmartData, read=read, labels=LABELS)
