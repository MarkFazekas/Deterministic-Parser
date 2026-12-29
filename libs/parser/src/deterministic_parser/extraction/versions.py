"""Finds out whether pdfminer.six reads the last version of a PDF.

A program can change a PDF by adding objects, a table of their places and an end to it. Without a proper end,
pdfminer.six takes the one of an earlier version, or it searches the file for objects and stops behind the first
version. It says nothing about either.
"""

import re
from typing import TYPE_CHECKING

from pdfminer.pdfdocument import PDFXRefFallback

from deterministic_parser.header import END, points_to_table

if TYPE_CHECKING:
    from pdfminer.pdfdocument import PDFDocument

# Only an end with lines of its own is one for pdfminer.six.
PROPER_END = re.compile(rb"(?<=[\r\n])startxref[ \t]*[\r\n]\s*\d+[ \t]*(?:[\r\n]|\Z)")
OBJECT = re.compile(rb"(?<!\w)(\d+)\s+\d+\s+obj\b")
# A file with one version has each of them once.
SINGLE_PARTS = (END, b"trailer", b"%%EOF")


def is_last_version(document: PDFDocument, pdf: bytes) -> bool:
    """Tells whether nothing speaks for a later version than the one that was opened."""
    end = pdf.rfind(END)
    if end >= 0 and OBJECT.search(pdf, end):
        # Somebody has started to add a version.
        return False
    was_searched = any(isinstance(table, PDFXRefFallback) for table in document.xrefs)
    if not was_searched and _is_proper(pdf, end):
        return True
    return not _has_versions(pdf)


def _is_proper(pdf: bytes, end: int) -> bool:
    has_own_lines = end >= 0 and PROPER_END.match(pdf, end) is not None
    return has_own_lines and points_to_table(pdf)


def _has_versions(pdf: bytes) -> bool:
    if any(pdf.count(part) > 1 for part in SINGLE_PARTS):
        return True
    numbers = OBJECT.findall(pdf)
    return len(numbers) > len(set(numbers))
