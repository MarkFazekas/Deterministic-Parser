"""Tests of the parse operation: a file with other bytes before the header of the PDF."""

import re
from typing import TYPE_CHECKING

import pytest
from checks import assert_unreadable, only, parse_as, read_text
from deterministic_parser import Complete, SchemaLibrary, UnknownLayout, UnreadableReason, parse_pdf
from made_pdfs import draw_lines, make_pdf, update_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary

DRAWING = draw_lines("Total 5")
PDF = make_pdf(DRAWING)
WHITESPACE = b"\r\n\t \0\f"
# The places of the objects and of their table.
PLACE = re.compile(rb"\d{10}(?= 00000 n)|(?<=startxref\n)\d+")
COUNTS = (1, 100, 1023)


@pytest.fixture
def library(make_library: MakeLibrary) -> SchemaLibrary:
    return make_library({"first": 'document.data.read("text", page)'})


def count_from_file_start(before: bytes, pdf: bytes) -> bytes:
    """Puts bytes before a PDF and moves the places that it states, which count from the header otherwise."""

    def move(place: re.Match[bytes]) -> bytes:  # noqa: WPS430 -- it needs the number of the bytes
        return b"%010d" % (int(place[0]) + len(before))

    moved = PLACE.sub(move, pdf)
    return before + moved


@pytest.mark.parametrize("count", COUNTS)
def test_places_may_count_from_the_header(library: SchemaLibrary, count: int) -> None:
    pdf = b"x" * count + PDF

    assert read_text(parse_as(Complete, pdf, library)) == "Total 5"


@pytest.mark.parametrize("count", COUNTS)
def test_places_may_count_from_the_file_start(library: SchemaLibrary, count: int) -> None:
    pdf = count_from_file_start(b"x" * count, PDF)

    assert read_text(parse_as(Complete, pdf, library)) == "Total 5"


def test_table_may_start_behind_a_line_break(library: SchemaLibrary) -> None:
    table = PDF.rindex(b"xref\n0 1")
    stated = b"startxref\n%d" % table
    line_break = b"startxref\n%d" % (table - 1)
    pdf = b"x" * 100 + PDF.replace(stated, line_break)

    assert read_text(parse_as(Complete, pdf, library)) == "Total 5"


def test_object_at_the_stated_place_is_no_table(library: SchemaLibrary) -> None:
    body, _, end = PDF.rpartition(b"startxref")
    # A file for the web has its table before most of the objects, with an end of its own.
    body += b"startxref\n0000000000\n%%EOF\n"
    table = PDF.rindex(b"xref\n0 1")
    # Counted from the header, the place of the table is the one of the last object.
    before = b"x" * (len(body) - table)
    pdf = b"%b99 0 obj\nnull\nendobj\nstartxref%b" % (body, end)

    assert read_text(parse_as(Complete, count_from_file_start(before, pdf), library)) == "Total 5"


def test_last_version_of_a_changed_file_is_read(library: SchemaLibrary) -> None:
    changed = update_pdf(PDF, draw_lines("Total 7"))
    pdf = b"x" * 100 + changed

    assert read_text(parse_as(Complete, pdf, library)) == "Total 7"


def test_ignored_bytes_cause_a_warning() -> None:
    answer = parse_pdf(b"Total 7\n" + PDF)

    assert only(answer.warnings).model_dump(exclude_none=True) == {
        "code": "bytes_before_header",
        "message": "The file has 8 bytes before the start of the PDF; they are not part of the data.",
    }


def test_whitespace_causes_no_warning() -> None:
    assert parse_pdf(WHITESPACE + PDF) == UnknownLayout()


@pytest.mark.parametrize(
    ("pdf", "reason"),
    [
        (bytes(1024) + PDF, UnreadableReason.NOT_A_PDF),
        (b"A text. " * 200 + b"A PDF starts with %PDF-1.7.", UnreadableReason.NOT_A_PDF),
        (b"A PDF starts with %PDF-1.7.", UnreadableReason.DAMAGED),
        (b"A PDF starts with %PDF-1.7 and ends with\nstartxref\n0\n%%EOF", UnreadableReason.DAMAGED),
        (b"x" * 100 + PDF[:400], UnreadableReason.DAMAGED),
    ],
    ids=["header too late", "long text", "short text", "text with an end", "cut off"],
)
def test_other_file_is_refused(pdf: bytes, reason: UnreadableReason) -> None:
    assert_unreadable(pdf, reason)
