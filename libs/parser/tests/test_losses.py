"""Tests of the parse operation: text that the extraction cannot read is never left out without a word."""

from typing import TYPE_CHECKING

import pytest
from checks import assert_unreadable, only, parse_as, read_text
from deterministic_parser import Complete, Incomplete, UnreadableReason
from deterministic_parser.result import Box
from made_pdfs import DRAWING, FORM, HELLO, draw_lines, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", *document.pages)'
FONT = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
MORE_TEXT = b" BT 50 600 Td (Total 99) Tj ET "
CID_FONT = (
    b"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Helvetica /DW 500 "
    b"/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> >>"
)
COMPOSITE_FONT = (
    b"/Font << /F1 %b /F2 << /Type /Font /Subtype /Type0 /BaseFont /Helvetica /Encoding %b "
    b"/DescendantFonts [%b] /ToUnicode 1001 0 R >> >>"
)
CMAP = (
    b"/CIDInit /ProcSet findresource begin begincmap /CMapName /Own def "
    b"1 begincodespacerange <0000> <FFFF> endcodespacerange %b endcmap end"
)
TO_UNICODE = make_stream(CMAP % b"1 beginbfrange <0000> <00FF> <0000> endbfrange")
OWN_CMAP = make_stream(CMAP % b"1 begincidrange <0000> <00FF> 0 endcidrange", b"/Type /CMap /CMapName /Own")
MATHEMATICAL_LETTER = make_stream(CMAP % b"1 beginbfchar <45> <D835DC00> endbfchar")
# An image of 16 bytes, one of which looks like the end of the image.
INLINE_IMAGE = b" q 9 0 0 9 300 300 cm BI /W 4 /H 4 /BPC 8 /CS /G ID abc EI (defghijk EI Q "


PAGE = Box(left=0, top=0, right=595, bottom=842)


def make_composite_pdf(encoding: bytes, codes: bytes) -> bytes:
    resources = COMPOSITE_FONT % (FONT, encoding, CID_FONT)
    drawing = b"%b BT /F2 12 Tf 50 600 Td <%b> Tj ET" % (HELLO, codes)
    return make_pdf(drawing, resources=resources, extra={1000: OWN_CMAP, 1001: TO_UNICODE})


def test_font_of_the_graphics_state_is_used(make_library: MakeLibrary) -> None:
    resources = b"/ExtGState << /G0 << /Font [1000 0 R 12] >> /G1 << /LW 1 >> >>"
    pdf = make_pdf(b"/G0 gs /G1 gs /Missing gs" + MORE_TEXT, resources=resources, extra={1000: FONT})

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Total 99"


def test_drawing_inherits_the_font_of_the_page(make_library: MakeLibrary) -> None:
    drawing = b"BT /F1 12 Tf 3 3 Td ET /X0 Do"
    form = make_stream(MORE_TEXT, FORM)
    pdf = make_pdf(drawing, resources=DRAWING, extra={1000: form})

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Total 99"


def test_drawing_inherits_the_render_mode_of_the_page(make_library: MakeLibrary) -> None:
    drawing = HELLO + b" 3 Tr /X0 Do"
    form = make_stream(MORE_TEXT, FORM)
    pdf = make_pdf(drawing, resources=DRAWING, extra={1000: form})

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Hello"
    assert only(answer.warnings).character_count == 7


def test_codes_of_a_composite_font_are_read(make_library: MakeLibrary) -> None:
    pdf = make_composite_pdf(b"/Identity-H", b"00390039")

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Hello\n99"


@pytest.mark.parametrize(
    "pdf",
    [
        make_pdf(MORE_TEXT + HELLO),
        make_composite_pdf(b"1000 0 R", b"00390039"),
        make_composite_pdf(b"/Unknown-H", b"00390039"),
        make_composite_pdf(b"/UniGB-UCS2-H", b"0039FFFF"),
        make_composite_pdf(b"/Identity-H", b"0039003900"),
    ],
    ids=["no font", "embedded code table", "unknown code table", "unknown code", "half a code"],
)
def test_unreadable_string_is_a_leftover(make_library: MakeLibrary, pdf: bytes) -> None:
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.failure is None
    lost = answer.leftovers[-1]
    assert set(lost.text) == {"\N{REPLACEMENT CHARACTER}"}
    assert lost.box == PAGE


def test_invisible_unreadable_string_is_only_a_warning(make_library: MakeLibrary) -> None:
    pdf = make_pdf(b"3 Tr" + MORE_TEXT + b"0 Tr " + HELLO)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert only(answer.warnings).code == "invisible_text"


def test_text_swallowed_by_an_image_is_a_leftover(make_library: MakeLibrary) -> None:
    second_page = HELLO + INLINE_IMAGE + draw_lines("Total 99")
    pdf = make_pdf(HELLO, second_page)

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    lost = only(answer.leftovers)
    assert (lost.text, lost.page) == ("\N{REPLACEMENT CHARACTER}" * 7, 2)


@pytest.mark.parametrize("distance", [0.2, 1], ids=["bold", "shadow"])
def test_text_printed_twice_hides_no_loss(make_library: MakeLibrary, distance: float) -> None:
    heading = draw_text(50, 300, "Heading")
    copy = draw_text(50 + distance, 300 + distance, "Heading")
    pdf = make_pdf(heading + copy + INLINE_IMAGE + draw_lines("Total 99"))

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert only(answer.leftovers).text == "\N{REPLACEMENT CHARACTER}" * 7


def test_text_printed_twice_is_no_loss(make_library: MakeLibrary) -> None:
    # PDFium takes the second one for other text, because it does not start with the same letter.
    heading = draw_text(50, 300, "Balloon")
    pdf = make_pdf(heading + draw_text(56.67, 300, "alloon"))

    parse_as(Complete, pdf, make_library({"first": READ_ALL}))


def test_character_of_two_units_is_no_loss(make_library: MakeLibrary) -> None:
    font = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 1000 0 R >> >>"
    pdf = make_pdf(draw_lines("E"), resources=font, extra={1000: MATHEMATICAL_LETTER})

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "\N{MATHEMATICAL BOLD CAPITAL A}"


@pytest.mark.parametrize("kind", [b"             ", b" /Type /Pagx "], ids=["missing", "wrong"])
def test_page_that_would_vanish_is_damage(kind: bytes) -> None:
    pdf = make_pdf(HELLO, HELLO, HELLO).replace(b"12 0 obj\n<< /Type /Page ", b"12 0 obj\n<<%b" % kind)

    assert_unreadable(pdf, UnreadableReason.DAMAGED)


def test_operator_with_spacing_starts_a_new_line(make_library: MakeLibrary) -> None:
    drawing = b"BT /F1 12 Tf 14 TL 50 600 Td (One) Tj 0 0 (Two) \" (Three) ' ET"

    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert read_text(answer) == "One\nTwo\nThree"
