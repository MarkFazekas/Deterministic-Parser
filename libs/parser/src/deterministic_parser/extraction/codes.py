"""Finds the codes of a string that pdfminer.six does not understand and leaves out."""

from typing import TYPE_CHECKING

from pdfminer.cmapdb import IdentityCMap, IdentityCMapByte
from pdfminer.pdffont import PDFCIDFont

if TYPE_CHECKING:
    from pdfminer.pdffont import PDFFont

# Stands for each of them.
UNDECODABLE = "\N{REPLACEMENT CHARACTER}"


def count_unknown(font: PDFFont | None, codes: bytes) -> int:
    """Counts the bytes of a string that pdfminer.six would pass over."""
    if font is None:
        return len(codes)
    if not isinstance(font, PDFCIDFont):
        return 0
    if isinstance(font.cmap, IdentityCMap):
        # Each code has two bytes, except in a table for single bytes.
        return 0 if isinstance(font.cmap, IdentityCMapByte) else len(codes) % 2
    unknown = 0
    # A code of several bytes leads through several tables.
    root = getattr(font.cmap, "code2cid", {})
    table = root
    for code in codes:
        found = table.get(code)
        unknown += found is None
        table = found if isinstance(found, dict) else root
    return unknown + (table is not root)
