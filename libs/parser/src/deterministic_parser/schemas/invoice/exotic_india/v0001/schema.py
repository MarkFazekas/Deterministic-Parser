"""Reads the invoices of the web shop Exotic India, which are pages that a browser has printed.

From top to bottom: a title, a greeting, a message, the number and the date, the items, which may continue on the next
pages, the total, and the addresses of the exporter and of the customer side by side.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema, SchemaError
from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.exotic_india.v0001.addresses import read_addresses
from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import find_start
from deterministic_parser.schemas.invoice.exotic_india.v0001.items import read_items
from deterministic_parser.schemas.invoice.exotic_india.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.exotic_india.v0001.model import ExoticIndiaData
from deterministic_parser.schemas.invoice.exotic_india.v0001.parts import find_parts
from deterministic_parser.schemas.invoice.exotic_india.v0001.top import read_top
from deterministic_parser.schemas.invoice.exotic_india.v0001.totals import find_symbol, read_totals

if TYPE_CHECKING:
    from deterministic_parser.schema import Document


def read(document: Document) -> None:
    """Finds all parts by their places first, because their labels together tell whether the language is known."""
    start = find_start(document.pages[0])
    if start is None:
        message = "The title is not on the first page"
        raise SchemaError(message)
    added = find_browser_lines(document.pages)
    added.claim(document, left=start.frame.left, right=start.frame.right)
    lines = [line for page in document.pages for line in added.leave_out(page).lines]
    parts = find_parts(start, lines)
    is_foreign = document.is_foreign(parts.list_labels())
    read_top(document, start, parts.top, is_foreign=is_foreign)
    read_items(document, parts.rows.items, find_symbol(parts.rows), is_foreign=is_foreign)
    read_totals(document, parts.rows, is_foreign=is_foreign)
    if parts.addresses:
        read_addresses(document, parts.addresses, is_foreign=is_foreign)
        return
    # The layout prints their labels in any case, also above an empty address.
    message = "The addresses below the total are missing, so the last page may be missing."
    document.warn("part_missing", message, lines[-1].page)


SCHEMA = Schema(model=ExoticIndiaData, read=read, labels=LABELS)
