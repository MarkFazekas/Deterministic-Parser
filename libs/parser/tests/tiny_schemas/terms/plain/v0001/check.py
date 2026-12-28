"""Recognises terms with a title and sections."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


def check(first_page: Text) -> bool:
    """Looks for a title that is larger than the text."""
    sizes = [line.size for line in first_page.lines]
    return bool(sizes) and sizes[0] > min(sizes)
