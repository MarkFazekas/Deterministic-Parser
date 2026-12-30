"""Lists the texts that tell the language of a document."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001.amounts import list_row_labels
from deterministic_parser.schemas.invoice.yettel.v0001.appendix import list_headings
from deterministic_parser.schemas.invoice.yettel.v0001.frame import find_title
from deterministic_parser.schemas.invoice.yettel.v0001.parties import list_party_labels
from deterministic_parser.schemas.invoice.yettel.v0001.terms import list_term_labels

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Document, Text


def list_labels(document: Document, to_pay: Text) -> Iterator[Text]:
    """Lists the texts whose place says that they are labels. Names of items are none, so they do not count."""
    first = document.pages[0]
    yield from filter(None, (find_title(first), to_pay))
    yield from list_party_labels(first)
    yield from list_term_labels(first)
    yield from list_row_labels(first)
    yield from list_headings(document.pages[1:])
