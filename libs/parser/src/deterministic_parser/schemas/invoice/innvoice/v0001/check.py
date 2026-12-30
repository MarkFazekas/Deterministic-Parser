"""Recognises the documents by their places, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.innvoice.v0001.sheet import find_foot, find_title

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the large title in the middle, and for the page number at the bottom."""
    return bool(find_title(first_page)) and find_foot(first_page) is not None
