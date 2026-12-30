"""Recognises the documents by their places, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001.frame import find_band, find_title

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the title in the middle, and for the amount to pay, the only other text in large letters."""
    return find_title(first_page) is not None and find_band(first_page) is not None
