"""Recognises the diaries, whose document type is checked already."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Accepts every diary."""
    return bool(first_page)
