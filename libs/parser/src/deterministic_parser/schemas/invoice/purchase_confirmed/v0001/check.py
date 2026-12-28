"""Recognises the receipts by their title. The layout is only known in English."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the title and the label beside it."""
    wordings = ("Your purchase is confirmed", "Amount paid")
    return all(map(first_page.find_words, wordings))
