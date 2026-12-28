"""Tests of the parse operation: a letter without a Unicode value is read if its glyph has a standard name."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete, SchemaLibrary
from made_fonts import (
    CAPITAL_I,
    HELVETICA,
    RAISED_HYPHEN,
    STEP,
    draw_glyphs,
    make_compact_font,
    make_compact_pdf,
    make_font,
    make_unnamed_pdf,
)
from made_pdfs import draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

GREETING = draw_text(50, 100, "Hello")
LETTER = draw_glyphs(50, 300, 1)
SIMPLE_FONT = (
    b"/Font << /F1 << /Type /Font /Subtype /%b /BaseFont /Helvetica /FirstChar 65 /LastChar 66 /Widths [500 500] "
    b"/ToUnicode 1000 0 R /FontDescriptor << /Type /FontDescriptor /FontName /Helvetica /Flags %d "
    b"/FontBBox [0 0 1000 1000] >> %b >> >>"
)
NO_VALUE = make_stream(
    b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
    b"1 beginbfchar <42> <0000> endbfchar endcmap end"
)
# The "B" is only the key of a drawing, which here is a bar.
DRAWN_FONT = (
    b"<< /Type /Font /Subtype /Type3 /FontBBox [0 0 500 700] /FontMatrix [.001 0 0 .001 0 0] /ToUnicode 1000 0 R "
    b"/CharProcs << /B 1001 0 R >> /Encoding << /Differences [66 /B] >> /FirstChar 66 /LastChar 66 /Widths [500] "
    b"/Resources << >> >>"
)
CHANGES = b"/Encoding << /Differences [66 /%b] >>"
COMMON = b"/Encoding << /BaseEncoding /WinAnsiEncoding /Differences [65 /A] >>"


@pytest.fixture
def library(make_library: MakeLibrary) -> SchemaLibrary:
    """Returns a library whose only schema claims all text."""
    return make_library({"first": 'document.data.read("text", *document.pages)'})


def make_simple_pdf(encoding: bytes, kind: bytes = b"Type1", flags: int = 32) -> bytes:
    """Makes a PDF with a font of single bytes that maps the "B" to U+0000."""
    font = SIMPLE_FONT % (kind, flags, encoding)
    drawing = draw_text(50, 100, "AB")
    return make_pdf(drawing, resources=font, extra={1000: NO_VALUE})


def test_name_of_a_drawing_proves_nothing(library: SchemaLibrary) -> None:
    fonts = b"/Font << /F1 %b /F2 %b >>" % (HELVETICA, DRAWN_FONT)
    drawing = make_stream(b"500 0 0 300 500 400 d1 0 300 500 100 re f")
    letter = draw_text(50, 300, "B").replace(b"/F1", b"/F2")
    extra = {1000: NO_VALUE, 1001: drawing}
    pdf = make_pdf(GREETING + letter, resources=fonts, extra=extra)

    answer = parse_as(Incomplete, pdf, library)

    assert answer.data == {"text": "Hello"}
    assert only(answer.leftovers).text == "\0"


@pytest.mark.parametrize("name", ["hyphen", "uni002D", "u002D", "hyphen.case", "sfthyphen", "uni2010", "uni2011"])
def test_standard_name_is_read(library: SchemaLibrary, name: str) -> None:
    font = make_font({name: STEP}, has_names=True)
    pdf = make_unnamed_pdf(font, LETTER)

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "-"
    assert only(answer.warnings).code == "identified_letters"


@pytest.mark.parametrize(
    "name", ["glyph00001", "a114", "two.sups", "uniE001", "uniD800", "uni00A0", "u110000", "uni2D"]
)
def test_other_name_proves_nothing(library: SchemaLibrary, name: str) -> None:
    font = make_font({name: STEP}, has_names=True)
    pdf = make_unnamed_pdf(font, GREETING + LETTER)

    answer = parse_as(Incomplete, pdf, library)

    assert only(answer.leftovers).text == "\0"


def test_code_table_of_the_font_proves_nothing(library: SchemaLibrary) -> None:
    font = make_font({"first": STEP}, characters={ord("A"): "first"})
    pdf = make_unnamed_pdf(font, GREETING + LETTER)

    answer = parse_as(Incomplete, pdf, library)

    assert only(answer.leftovers).text == "\0"


def test_name_decides_between_letters_that_look_alike(library: SchemaLibrary) -> None:
    font = make_font({"I": CAPITAL_I}, has_names=True)
    pdf = make_unnamed_pdf(font, LETTER)

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "I"


def test_name_against_the_outline_proves_nothing(library: SchemaLibrary) -> None:
    font = make_font({"minus": RAISED_HYPHEN}, has_names=True)
    pdf = make_unnamed_pdf(font, GREETING + LETTER)

    answer = parse_as(Incomplete, pdf, library)

    assert only(answer.leftovers).text == "\0"


@pytest.mark.parametrize("is_open_type", [False, True], ids=["alone", "in OpenType"])
def test_name_in_a_compact_font_is_read(library: SchemaLibrary, *, is_open_type: bool) -> None:
    font = make_compact_font("hyphen", is_open_type=is_open_type)
    pdf = make_compact_pdf(font, LETTER)

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "-"


@pytest.mark.parametrize(
    ("pdf", "text"),
    [
        (make_simple_pdf(CHANGES % b"hyphen"), "A-"),
        (make_simple_pdf(CHANGES % b"hyphen", b"TrueType"), "A-"),
        (make_simple_pdf(b"/Encoding /WinAnsiEncoding"), "AB"),
        (make_simple_pdf(COMMON), "AB"),
    ],
    ids=["changed", "TrueType", "common", "common with changes"],
)
def test_letter_named_by_the_encoding_is_read(library: SchemaLibrary, pdf: bytes, text: str) -> None:
    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == text
    assert only(answer.warnings).character_count == 1


@pytest.mark.parametrize(
    "pdf",
    [
        make_simple_pdf(b""),
        make_simple_pdf(CHANGES % b"g1"),
        make_simple_pdf(CHANGES % b"hyphen", b"TrueType", flags=4),
    ],
    ids=["no encoding", "unknown name", "signs of its own"],
)
def test_encoding_without_a_name_proves_nothing(library: SchemaLibrary, pdf: bytes) -> None:
    answer = parse_as(Incomplete, pdf, library)

    assert only(answer.leftovers).text == "\0"
