"""Recognises the documents by their places, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import find_box_labels, find_foot

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the labels of the two boxes side by side, and for the page number and the copy at the bottom."""
    return find_box_labels(first_page) is not None and find_foot(first_page) is not None
