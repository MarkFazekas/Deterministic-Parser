"""Tests of the parse operation: a letter that its font does not name is read only if its outline is a known one."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete, SchemaLibrary
from made_fonts import (
    CAPITAL_I,
    MINUS,
    RAISED_BRACKET,
    RAISED_EN_DASH,
    RAISED_HYPHEN,
    SMALL_L,
    STEP,
    Outline,
    Point,
    draw_bar,
    draw_glyphs,
    make_font,
    make_unnamed_pdf,
)
from made_pdfs import draw_text

if TYPE_CHECKING:
    from collections.abc import Sequence

    from conftest import MakeLibrary

GREETING = draw_text(50, 100, "Hello")
# An image of 16 bytes, one of which looks like the end of the image, so that what follows it is lost.
INLINE_IMAGE = b" q 9 0 0 9 300 300 cm BI /W 4 /H 4 /BPC 8 /CS /G ID abc EI (defghijk EI Q "
HYPHEN_FONT = make_font({"first": RAISED_HYPHEN})
# Its only letter has 2002 points.
LONG_CONTOUR = ((0, 0), (1, 1)) * 1001
LONG_FONT = make_font({"first": (LONG_CONTOUR,)})
HYPHEN = draw_glyphs(50, 300, 1)


@pytest.fixture
def library(make_library: MakeLibrary) -> SchemaLibrary:
    """Returns a library whose only schema claims all text."""
    return make_library({"first": 'document.data.read("text", *document.pages)'})


def move(outline: Outline, right: float, up: float) -> Outline:
    """Moves an outline by some units of its font, of which there are 2816 in the font size."""
    return tuple(_change(contour, right, up) for contour in outline)


def _change(contour: Sequence[Point], right: float, up: float) -> list[Point]:
    return [(across + right, height + up) for across, height in contour]


def test_letter_with_a_known_outline_is_read(library: SchemaLibrary) -> None:
    number = draw_text(50, 100, "AB") + draw_glyphs(63.34, 100, 1)
    pdf = make_unnamed_pdf(HYPHEN_FONT, number + draw_text(68.34, 100, "12"))

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "AB-12"
    warning = only(answer.warnings)
    assert warning.code == "identified_letters"
    assert (warning.page, warning.character_count) == (1, 1)


@pytest.mark.parametrize(
    ("outline", "letter"),
    [(RAISED_EN_DASH, "\N{EN DASH}"), (MINUS, "\N{MINUS SIGN}"), (RAISED_BRACKET, "[")],
    ids=["en dash", "minus", "bracket"],
)
def test_dashes_are_told_apart(library: SchemaLibrary, outline: Outline, letter: str) -> None:
    font = make_font({"first": outline})
    pdf = make_unnamed_pdf(font, HYPHEN)

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == letter


@pytest.mark.parametrize(
    "outline",
    [
        CAPITAL_I,
        SMALL_L,
        STEP,
        move(RAISED_HYPHEN, 0, 1),
        move(RAISED_HYPHEN, 1, 0),
        RAISED_HYPHEN * 2,
        (),
    ],
    ids=["capital I", "small L", "unknown", "higher", "further right", "two contours", "empty"],
)
def test_uncertain_letter_stays_a_leftover(library: SchemaLibrary, outline: Outline) -> None:
    font = make_font({"first": outline})
    pdf = make_unnamed_pdf(font, GREETING + HYPHEN)

    answer = parse_as(Incomplete, pdf, library)

    assert answer.data == {"text": "Hello"}
    assert only(answer.leftovers).text == "\0"
    assert answer.warnings == ()


def test_outline_is_compared_in_the_units_of_the_font(library: SchemaLibrary) -> None:
    # Everything is twice as large as in Inter, whose font size has 2816 units.
    doubled = draw_bar(400, 1828, 2192, 2268)
    font = make_font({"first": doubled}, units=5632)
    pdf = make_unnamed_pdf(font, HYPHEN)

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "-"


def test_table_of_the_glyph_numbers_is_followed(library: SchemaLibrary) -> None:
    font = make_font({"first": RAISED_EN_DASH, "second": RAISED_HYPHEN})
    # The code 1 draws the glyph 2.
    pdf = make_unnamed_pdf(font, HYPHEN, glyph_map=b"\0\0\0\2")

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "-"


@pytest.mark.parametrize(
    "pdf",
    [
        make_unnamed_pdf(b"", GREETING + HYPHEN),
        make_unnamed_pdf(HYPHEN_FONT[:60], GREETING + HYPHEN),
        make_unnamed_pdf(HYPHEN_FONT[:300], GREETING + HYPHEN),
        make_unnamed_pdf(HYPHEN_FONT, GREETING + HYPHEN).replace(b"/FontFile2", b"/OtherFile"),
        make_unnamed_pdf(HYPHEN_FONT, GREETING + draw_glyphs(50, 300, 0)),
        make_unnamed_pdf(HYPHEN_FONT, GREETING + draw_glyphs(50, 300, 9)),
        make_unnamed_pdf(LONG_FONT, GREETING + HYPHEN),
    ],
    ids=["empty", "60 bytes", "300 bytes", "not embedded", "missing letter", "no glyph", "many points"],
)
def test_font_without_a_usable_outline(library: SchemaLibrary, pdf: bytes) -> None:
    answer = parse_as(Incomplete, pdf, library)

    assert answer.data == {"text": "Hello"}
    assert len(answer.leftovers) == 1


def test_valid_value_is_never_replaced(library: SchemaLibrary) -> None:
    pdf = make_unnamed_pdf(HYPHEN_FONT, HYPHEN).replace(b"<0001> <0000>", b"<0001> <0078>")

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "x"
    assert answer.warnings == ()


def test_one_warning_names_all_pages(library: SchemaLibrary) -> None:
    pdf = make_unnamed_pdf(HYPHEN_FONT, HYPHEN, GREETING, draw_glyphs(50, 100, 1, 1))

    answer = parse_as(Complete, pdf, library)

    warning = only(answer.warnings)
    assert (warning.page, warning.character_count) == (None, 3)
    assert "1, 3" in warning.message


@pytest.mark.parametrize("distance", [0, 0.3], ids=["same place", "bold"])
def test_unnamed_letter_drawn_twice_counts_once(library: SchemaLibrary, distance: float) -> None:
    drawing = GREETING + HYPHEN + draw_glyphs(50 + distance, 300, 1)
    pdf = make_unnamed_pdf(HYPHEN_FONT, drawing)

    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "Hello\n-"
    assert {warning.code for warning in answer.warnings} == {"identified_letters", "repeated_text"}


def test_two_letters_at_one_place_do_not_become_one(library: SchemaLibrary) -> None:
    font = make_font({"first": RAISED_HYPHEN, "second": RAISED_BRACKET})
    drawing = HYPHEN + draw_glyphs(50, 300, 2)

    parse_as(Incomplete, make_unnamed_pdf(font, GREETING + drawing), library)


def test_letters_of_two_fonts_with_one_name_stay_two(library: SchemaLibrary) -> None:
    bracket = HYPHEN.replace(b"/F2", b"/F3")
    namesake = make_font({"first": RAISED_BRACKET})
    pdf = make_unnamed_pdf(HYPHEN_FONT, GREETING + HYPHEN + bracket, namesake=namesake)

    parse_as(Incomplete, pdf, library)


@pytest.mark.parametrize("copies", [1, 2], ids=["once", "bold"])
def test_unnamed_letters_hide_no_loss(library: SchemaLibrary, copies: int) -> None:
    hyphens = draw_glyphs(50, 300, 1, 1, 1) * copies
    lost = INLINE_IMAGE + draw_text(50, 100, "Total 99")
    pdf = make_unnamed_pdf(HYPHEN_FONT, hyphens + lost)

    answer = parse_as(Incomplete, pdf, library)

    assert answer.data == {"text": "---"}
    assert only(answer.leftovers).text == "\N{REPLACEMENT CHARACTER}" * 7
