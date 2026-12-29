"""Finds out whether pdfminer.six reads the last version of a PDF.

A program can change a PDF by adding objects, a table of their places and an end to it. Without a proper end,
pdfminer.six takes the one of an earlier version, or it searches the file for objects and stops behind the first
version. It says nothing about either.
"""

import re
from typing import TYPE_CHECKING

from pdfminer.pdfdocument import PDFXRefFallback, PDFXRefStream

from deterministic_parser.header import END, points_to_table

if TYPE_CHECKING:
    from pdfminer.pdfdocument import PDFBaseXRef, PDFDocument

# Only an end with lines of its own is one for pdfminer.six.
PROPER_END = re.compile(rb"[\r\n][ \t]*startxref[ \t]*[\r\n]\s*\d+[ \t]*(?:[\r\n]|\Z)")
OBJECT = re.compile(rb"(?<!\w)(\d+)\s+\d+\s+obj\b")
# Behind a digit it is only the rest of another number.
OBJECT_AT_PLACE = re.compile(rb"(?:\s+|(?<!\d))(\d+)\s+\d+\s+obj\b")
# More bytes than any program needs for the numbers of an object and the blanks around them.
LONGEST_START = 200
# A file with one version has each of them once.
SINGLE_PARTS = (END, b"trailer", b"%%EOF")


def is_last_version(document: PDFDocument, pdf: bytes) -> bool:
    """Tells whether nothing speaks for a later version than the one that was opened."""
    end = pdf.rfind(END)
    if end >= 0 and OBJECT.search(pdf, end):
        # Somebody has started to add a version.
        return False
    was_searched = any(isinstance(table, PDFXRefFallback) for table in document.xrefs)
    if was_searched or not _is_proper(document, pdf, end):
        return not _has_versions(pdf)
    return _finds_changes(document.xrefs, pdf)


def _is_proper(document: PDFDocument, pdf: bytes, end: int) -> bool:
    line_breaks = [pdf.rfind(line_break, 0, end) for line_break in (b"\n", b"\r")]
    if PROPER_END.match(pdf, max(*line_breaks, 0)) is None:
        return False
    # pdfminer.six has checked that such an object is a table.
    return isinstance(document.xrefs[0], PDFXRefStream) or points_to_table(pdf)


def _finds_changes(tables: list[PDFBaseXRef], pdf: bytes) -> bool:
    """Tells whether each object that replaces an older one is at its place; if not, pdfminer.six takes the older one."""
    known: set[int] = set()
    for table in reversed(tables):
        numbers = _list_numbers(table)
        replaced = known & numbers
        if not all(_is_found(table, number, pdf) for number in replaced):
            return False
        known |= numbers
    return True


def _list_numbers(table: PDFBaseXRef) -> set[int]:
    if not isinstance(table, PDFXRefStream):
        return set(table.get_objids())
    # Its own list is wrong if the numbers have gaps.
    numbers: set[int] = set()
    for start, count in table.ranges:
        numbers.update(range(start, start + count))
    return numbers


def _is_found(table: PDFBaseXRef, number: int, pdf: bytes) -> bool:
    try:
        container, place, _ = table.get_pos(number)
    except KeyError:
        # The table says that there is no such object any more.
        return True
    return container is not None or _is_object(pdf, place, number)


def _is_object(pdf: bytes, place: int, number: int) -> bool:
    found = OBJECT_AT_PLACE.match(pdf, place, place + LONGEST_START)
    return found is not None and int(found[1]) == number


def _has_versions(pdf: bytes) -> bool:
    if any(pdf.count(part) > 1 for part in SINGLE_PARTS):
        return True
    numbers = OBJECT.findall(pdf)
    return len(numbers) > len(set(numbers))
