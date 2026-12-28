"""Recognises the statements of River Bank."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the name of the bank."""
    return first_page.find_words("River Bank") is not None
