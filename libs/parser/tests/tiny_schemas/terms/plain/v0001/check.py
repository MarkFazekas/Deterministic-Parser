"""Recognises terms with a title and sections."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE_SIZE = 20


def check(first_page: Text) -> bool:
    """Looks at the size of the first line."""
    return bool(first_page) and first_page.lines[0].size >= TITLE_SIZE
