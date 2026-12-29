"""Finds the header of a PDF, which may have other bytes before it."""

import re

HEADER = b"%PDF-"
# Readers accept a header that starts anywhere in the first 1024 bytes.
HEADER_AREA = 1024
SEARCHED = HEADER_AREA + len(HEADER) - 1
WHITESPACE = b"\0\t\n\f\r "
TABLE_PLACE = re.compile(rb"\s+(\d{1,10})")
# The table of the objects is written out or is an object itself. Behind a digit it is only the rest of a number. Some
# programs state the place of the line break before it.
TABLE_START = re.compile(rb"(?<!\d)\s*(?:xref|\d+\s+\d+\s+obj)\b")


def find_header(pdf: bytes) -> int | None:
    """Returns where the header starts, if it is near the start of the file."""
    start = pdf.find(HEADER, 0, SEARCHED)
    return None if start < 0 else start


def cut_before_header(pdf: bytes) -> bytes:
    """Leaves out the bytes before the header if the places that the PDF states count from the header.

    PDFium finds the objects in both cases, but pdfminer.six counts from the start of the file only.
    """
    start = find_header(pdf)
    if not start:
        return pdf
    # The last one counts, because a program that changes a PDF may add its changes at the end.
    place = TABLE_PLACE.match(pdf.rpartition(b"startxref")[-1])
    if place is None:
        return pdf
    table = start + int(place[1])
    return pdf[start:] if TABLE_START.match(pdf, table) else pdf


def count_ignored(pdf: bytes) -> int:
    """Counts the bytes before the header, unless they are only whitespace, which says nothing."""
    before = pdf[: find_header(pdf)]
    return len(before) if before.strip(WHITESPACE) else 0
