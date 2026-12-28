"""Splits a character in the way of PDFium, so that the characters of both libraries can be compared."""

import re
from collections import Counter
from struct import unpack
from typing import TYPE_CHECKING
from unicodedata import normalize

from deterministic_parser.extraction.records import UNKNOWN_CID

if TYPE_CHECKING:
    from collections.abc import Iterable

# Ligatures and letters of a certain shape, which PDFium counts as the letters that they stand for.
PRESENTATION_FORMS = re.compile("[\ufb00-\ufdff\ufe70-\ufeff]")


# Where a character is, and its position in the text of PDFium.
type Unit = tuple[float, float, int]
SOFT_HYPHEN = 0xAD
# The last one is what PDFium has instead of a hyphen that splits a word at the end of a line.
HYPHENS = frozenset((ord("-"), SOFT_HYPHEN, 2))


def find_equal_codes(code: int) -> frozenset[int]:
    """Returns all codes that PDFium may have for a code."""
    return HYPHENS if code in HYPHENS else frozenset((code,))


def split_units(text: str) -> tuple[int, ...]:
    """Returns the codes that PDFium has for a character: the letters of a ligature, and units of UTF-16."""
    if len(text) == 1 and text.isascii():
        return (ord(text),)
    if not text or UNKNOWN_CID.fullmatch(text):
        return (0,)
    shown = normalize("NFKC", text) if PRESENTATION_FORMS.search(text) else text
    units = shown.encode("utf-16-le", "surrogatepass")
    return unpack(f"<{len(units) // 2}H", units)


def count_units(texts: Iterable[str]) -> Counter[int]:
    """Counts the codes that PDFium has for some characters."""
    units: Counter[int] = Counter()
    for text, count in Counter(texts).items():
        for code in split_units(text):
            units[code] += count
    return units
