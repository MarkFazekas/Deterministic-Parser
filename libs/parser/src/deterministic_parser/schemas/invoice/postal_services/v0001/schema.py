"""Reads the invoices of a company for postal services, in any language.

The first page has the parties, the dates, the items and the totals. The next one has two tables of the post offices,
which show the same net amounts by post office and by day. Longer tables go on at the next pages.

The originals are in another language than the samples. If any label is known, each of them must be. If none is, the places,
the forms of the values and the sums must tell what each text is.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.invoice.postal_services.v0001.body import find_body
from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims
from deterministic_parser.schemas.invoice.postal_services.v0001.columns import find_blocks
from deterministic_parser.schemas.invoice.postal_services.v0001.items import find_table
from deterministic_parser.schemas.invoice.postal_services.v0001.labels import LABELS
from deterministic_parser.schemas.invoice.postal_services.v0001.missing import warn_about_missing
from deterministic_parser.schemas.invoice.postal_services.v0001.model import PostalServicesData
from deterministic_parser.schemas.invoice.postal_services.v0001.pages import BODY_BOTTOM, find_frames
from deterministic_parser.schemas.invoice.postal_services.v0001.reading import read_blocks, read_body
from deterministic_parser.schemas.invoice.postal_services.v0001.top import list_top_labels, read_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.items import ItemTable

# Below the number of the invoice.
HEAD_TOP = 125


def read(document: Document) -> None:
    """Finds all labels first, because together they tell whether the language is known."""
    frames = find_frames(document)
    table = find_table(frames)
    body = find_body(table, document.pages) if table else None
    blocks = find_blocks(_find_head(document.pages[0], table))
    printed = [*list_top_labels(frames), *blocks.list_labels()]
    printed += body.list_labels() if body else ()
    claims = Claims(document, printed)
    read_top(claims, frames)
    read_blocks(claims, blocks)
    if body:
        read_body(claims, body)
    warn_about_missing(claims)


def _find_head(page: Text, table: ItemTable | None) -> Text:
    """Finds the part of the first page above the items."""
    header = table.header.lines[0] if table else None
    is_here = header is not None and header.page == page.page
    bottom = header.top - 1 if header and is_here else BODY_BOTTOM
    return page.within(top=HEAD_TOP, bottom=bottom)


SCHEMA = Schema(model=PostalServicesData, read=read, labels=LABELS)
