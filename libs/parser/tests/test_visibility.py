"""Tests of the parse operation: text that cannot be seen blocks nothing and is no data."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete, NoReadableText, UnknownLayout, parse_pdf
from made_pdfs import DRAWING, draw_lines, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
SEEN = draw_text(50, 100, "Seen")
SECRET = draw_text(50, 200, "secret text")
BLACK_BOX = b"0 g 40 600 300 100 re f "
WHITE_BOX = b"1 g 40 600 300 100 re f "
PIXEL = b"/Subtype /Image /Width 1 /Height 1 /ColorSpace /DeviceGray /BitsPerComponent 8"
WHITE_PIXEL = make_stream(b"\xff", PIXEL)
IMAGE = b"q 300 0 0 100 40 600 cm /X0 Do Q "


@pytest.mark.parametrize(
    "hidden",
    [
        b"3 Tr " + SECRET,
        draw_text(-200, 200, "secret text"),
        draw_text(50, 900, "secret text"),
        b"1 g " + SECRET,
        b"1 1 1 rg " + SECRET,
        b"0 0 0 0 k " + SECRET,
        BLACK_BOX + SECRET,
        b"1 0 0 rg 40 600 300 100 re f " + SECRET,
        b"1 Tr 1 G " + SECRET,
        b"7 Tr " + SECRET,
        b"0 g " + SECRET + WHITE_BOX,
        b"0 g " + SECRET + BLACK_BOX,
        IMAGE + b"1 g " + SECRET,
        b"0 g " + SECRET + IMAGE,
    ],
    ids=[
        "invisible mode",
        "left of the page",
        "below the page",
        "white",
        "white in RGB",
        "white in CMYK",
        "black on black",
        "red on red",
        "white outline",
        "only a clip",
        "under white",
        "under black",
        "white on a white image",
        "under an image",
    ],
)
def test_invisible_text_is_only_a_warning(make_library: MakeLibrary, hidden: bytes) -> None:
    drawing = b" ".join((SEEN, b"q", hidden, b"Q"))
    pdf = make_pdf(drawing, resources=DRAWING, extra={1000: WHITE_PIXEL})

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen"
    warning = only(answer.warnings)
    assert (warning.code, warning.page, warning.character_count) == ("invisible_text", 1, 10)


@pytest.mark.parametrize(
    "drawing",
    [
        BLACK_BOX + b"1 g " + SECRET,
        WHITE_BOX + b"0 g " + SECRET,
        b"0.9 g " + SECRET,
        b"0 g " + SECRET + b"1 g 40 600 12 100 re f ",
        b"0 g " + SECRET + b"1 g 40 641 300 1 re f ",
        IMAGE + b"0 g " + SECRET,
        b"/Separation cs 1 scn " + SECRET,
        b"/P0 gs 0 g " + SECRET + b"/G0 gs " + WHITE_BOX,
        b"q 0 0 1 1 re W n Q 2 Tr 1 g 0 G " + SECRET,
    ],
    ids=[
        "white on black",
        "black on white",
        "light grey",
        "half covered",
        "crossed out",
        "on an image",
        "unknown colour",
        "under glass",
        "white with an outline",
    ],
)
def test_visible_text_is_offered(make_library: MakeLibrary, drawing: bytes) -> None:
    glass = DRAWING + b" /ExtGState << /G0 << /ca 0.5 >> >>"
    pdf = make_pdf(drawing, resources=glass, extra={1000: WHITE_PIXEL})

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "secret text"
    assert answer.warnings == ()


FRAME = b" 0 g 5 5 585 832 re 10 10 575 822 re f* "
GLYPH_FONT = (
    b"/Font << /F1 << /Type /Font /Subtype /Type3 /FontBBox [0 0 1 1] /FontMatrix [1 0 0 1 0 0] "
    b"/CharProcs << /a 1000 0 R >> /Encoding << /Differences [97 /a] >> /FirstChar 97 /LastChar 97 /Widths [10] "
    b"/Resources << >> /ToUnicode 1001 0 R >> >>"
)
GLYPH_NAMES = (
    b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
    b"1 beginbfchar <61> <0041> endbfchar endcmap end"
)


def test_frame_around_the_page_hides_nothing(make_library: MakeLibrary) -> None:
    # A picture of the page is too coarse for text of this size.
    pdf = make_pdf(draw_text(50, 100, "Tiny", 0.2) + FRAME)

    assert parse_as(Complete, pdf, make_library({"first": READ_ALL})).warnings == ()


def test_coarse_picture_proves_nothing(make_library: MakeLibrary) -> None:
    pdf = make_pdf(b"1 g " + SECRET).replace(b"/MediaBox [0 0 595 842]", b"/MediaBox [0 0 9000 9000]")

    assert parse_as(Complete, pdf, make_library({"first": READ_ALL})).warnings == ()


@pytest.mark.parametrize(
    "after",
    [b"", FRAME, b" 1 g 0 0 595 842 re f"],
    ids=["alone", "in a frame", "under white"],
)
def test_drawn_glyphs_are_visible(make_library: MakeLibrary, after: bytes) -> None:
    # The glyph is drawn far above the place that its font states.
    glyph = make_stream(b"10 0 0 0 1 1 d1 0 5 10 4 re f")
    extra = {1000: glyph, 1001: make_stream(GLYPH_NAMES)}
    drawing = b"0 g BT /F1 1 Tf 50 600 Td (a) Tj ET" + after
    pdf = make_pdf(drawing, resources=GLYPH_FONT, extra=extra)

    assert parse_as(Complete, pdf, make_library({"first": READ_ALL})).warnings == ()


def test_only_invisible_text_is_no_readable_text() -> None:
    answer = parse_pdf(make_pdf(b"3 Tr " + SECRET))

    assert isinstance(answer, NoReadableText)
    assert [warning.code for warning in answer.warnings] == ["invisible_text"]


def test_unknown_layout_warns_about_invisible_text() -> None:
    answer = parse_pdf(make_pdf(b"", SEEN + b"3 Tr " + SECRET))

    assert isinstance(answer, UnknownLayout)
    assert [warning.page for warning in answer.warnings] == [2]


def test_only_undecodable_text_is_no_readable_text() -> None:
    font = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Sample /Encoding << /Differences [65 /g1] >> >> >>"

    pdf = make_pdf(draw_lines("AA"), resources=font)

    assert parse_pdf(pdf) == NoReadableText()


def test_glyph_with_a_known_name_is_readable(make_library: MakeLibrary) -> None:
    encoding = b"/Encoding << /Differences [65 /Euro 66 /g1] >>"
    font = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Sample %b >> >>" % encoding

    pdf = make_pdf(draw_lines("AB"), resources=font)

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.data == {"text": "\N{EURO SIGN}"}
    assert len(answer.leftovers) == 1


def test_text_across_the_edge_of_the_page_is_visible(make_library: MakeLibrary) -> None:
    black = draw_text(-3, 100, "Edge")
    white = draw_text(592, 200, "W")
    drawing = b" 1 g ".join((black, white))
    pdf = make_pdf(drawing)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Edge"
    assert only(answer.warnings).character_count == 1


SENTENCE = "Secret text of the program"
KNOW_SENTENCE = f'document.invisible_text("mark", "{SENTENCE}")'
HIDDEN = b"q 3 Tr %b Q "
MARK = HIDDEN % draw_text(50, 200, SENTENCE)
READ_AND_KNOW = f"{READ_ALL}\n{KNOW_SENTENCE}"


def test_sentence_that_the_schema_knows(make_library: MakeLibrary) -> None:
    """It comes back as a text that is no data, and a warning would tell nothing."""
    library = make_library({"first": READ_AND_KNOW})
    answer = parse_as(Complete, make_pdf(SEEN + MARK), library)

    mark = only(answer.variable_texts)
    assert (mark.name, mark.text) == ("mark", SENTENCE)
    assert not answer.warnings


@pytest.mark.parametrize("hidden", [SECRET, draw_text(50, 220, "17")])
def test_other_invisible_text_beside_a_known_sentence(make_library: MakeLibrary, hidden: bytes) -> None:
    drawing = b"".join((SEEN, MARK, HIDDEN % hidden))
    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": READ_AND_KNOW}))

    assert not answer.variable_texts
    assert only(answer.warnings).code == "invisible_text"


def test_known_sentence_on_one_page_only(make_library: MakeLibrary) -> None:
    other = draw_text(50, 100, "Also seen")
    read_pages = 'document.data.read("text", *document.pages)'
    library = make_library({"first": f"{read_pages}\n{KNOW_SENTENCE}"})
    pdf = make_pdf(SEEN + MARK, other + HIDDEN % SECRET)
    answer = parse_as(Complete, pdf, library)

    assert only(answer.warnings).page == 2


def test_known_sentence_in_an_incomplete_document(make_library: MakeLibrary) -> None:
    library = make_library({"first": KNOW_SENTENCE})

    assert not parse_as(Incomplete, make_pdf(SEEN + MARK), library).warnings


def test_sentence_that_no_schema_knows(make_library: MakeLibrary) -> None:
    library = make_library({"first": READ_ALL})
    answer = parse_as(Complete, make_pdf(SEEN + MARK), library)

    assert only(answer.warnings).code == "invisible_text"


def test_only_the_hidden_sentence_is_returned(make_library: MakeLibrary) -> None:
    """A schema can ask for several sentences, and each question has its own answer."""
    drawing = b" ".join((SEEN, b"q 3 Tr", SECRET, b"Q"))
    asked = ("first", "a sentence of another program"), ("second", "secret text"), ("third", "one more sentence")
    questions = [f"document.invisible_text{question}" for question in asked]
    library = make_library({"first": "\n".join((READ_ALL, *questions))})

    answer = parse_as(Complete, make_pdf(drawing), library)

    found = only(answer.variable_texts)
    assert (found.name, found.text) == ("second", "secret text")
    assert not answer.warnings
