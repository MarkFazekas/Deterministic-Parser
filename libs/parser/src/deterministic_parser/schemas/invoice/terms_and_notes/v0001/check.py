"""Recognises the receipts by the title, which is the first line. The layout is only known in English."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Compares the first line. The table can start on the second page, so nothing else is certain."""
    return first_page.lines[0].text == "RECEIPT"
