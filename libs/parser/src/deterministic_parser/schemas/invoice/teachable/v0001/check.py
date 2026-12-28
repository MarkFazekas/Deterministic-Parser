"""Recognises the receipts by their labels. The first page may end before the totals and the supplier."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# Each part of the receipt can be missing, except for the last one.
WORDINGS = (
    "Thanks for purchasing",
    "Contact Information",
    "Billing Info",
    "Teachable",
)


def check(first_page: Text) -> bool:
    """Looks for any of the wordings."""
    return any(first_page.find_words(wording) for wording in WORDINGS)
