"""Recognises the documents by the places and the sizes of the title, the headline and the header of the table."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.stripe.v0001.frame import find_top

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for three texts of three sizes at the left edge, the last of which reaches the right edge."""
    return find_top(first_page) is not None
