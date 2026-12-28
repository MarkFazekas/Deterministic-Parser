"""Decides whether what a PDF states for a character is a text."""

from unicodedata import category

from deterministic_parser.extraction.codes import UNDECODABLE
from deterministic_parser.extraction.records import UNKNOWN_CID

# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))


def is_valid(text: str) -> bool:
    """Tells whether a text has a valid Unicode value."""
    if len(text) == 1 and text.isascii():
        return text.isprintable()
    if not text or UNDECODABLE in text or UNKNOWN_CID.fullmatch(text):
        return False
    return not INVALID_CATEGORIES.intersection(map(category, text))
