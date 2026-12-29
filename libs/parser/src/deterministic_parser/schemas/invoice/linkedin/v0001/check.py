"""Recognises the invoices by the title and the page number, which are on every page."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for two texts that every document has. The table can start on the second page."""
    return bool(first_page.find_words("Tax Invoice") and first_page.find_words("Page 1 of"))
