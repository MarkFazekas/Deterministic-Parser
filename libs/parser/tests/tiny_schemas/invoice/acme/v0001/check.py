"""Recognises the invoices of Acme."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for the name of the seller."""
    return first_page.find_words("Acme Ltd") is not None
