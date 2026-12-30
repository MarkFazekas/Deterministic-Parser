"""Recognises the documents by their places, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.libristo.v0001.frame import find_kind, find_thanks

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the kind of the document at the top right, and for the large sentence at the bottom left."""
    return find_kind(first_page) is not None and find_thanks(first_page) is not None
