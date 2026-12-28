"""Tests of the parse operation: text that is fully transparent or clipped away completely is not seen."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete
from made_pdfs import DRAWING, FORM, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
SEEN = draw_text(50, 100, "Seen")
# Its baseline is at 642 from the bottom, and it is 49 points long.
SECRET = draw_text(50, 200, "secret text")
STATES = (
    b" /ExtGState << /None << /ca 0 /CA 0 >> /Fill << /ca 0 >> /Line << /CA 0 >> /Half << /ca 0.5 >> /Full << /ca 1 >> "
    b"/Odd << /ca /None >> /Mask << /SMask 1001 0 R >> /Open << /SMask 1002 0 R >> /NoMask << /SMask /None >> >>"
)
MASK = b"<< /S /Luminosity /G %d 0 R >>"
GROUP = FORM + b" /Group << /S /Transparency /CS /DeviceGray >>"
TRIANGLE = b"%d 600 m 300 600 l 300 700 l h W n "


def make_state_pdf(drawing: bytes, form: bytes = SECRET, entries: bytes = FORM) -> bytes:
    """Makes a PDF with some graphics states, and with a form for the operator `/X0 Do`."""
    extra = {
        1000: make_stream(form, entries),
        1001: MASK % 1003,
        1002: MASK % 1004,
        1003: make_stream(b"0 g 0 0 595 842 re f", GROUP),
        1004: make_stream(b"1 g 0 0 595 842 re f", GROUP),
    }
    resources = DRAWING + STATES
    return make_pdf(b"%b q %b Q" % (SEEN, drawing), resources=resources, extra=extra)


@pytest.mark.parametrize(
    "pdf",
    [
        make_state_pdf(b"/Fill gs " + SECRET),
        make_state_pdf(b"/Line gs 1 Tr " + SECRET),
        make_state_pdf(b"/None gs 2 Tr " + SECRET),
        make_state_pdf(b"0.9 g 40 600 300 100 re f 0 g /None gs " + SECRET),
        make_state_pdf(b"/Fill gs /X0 Do"),
        make_state_pdf(b"/Fill gs /X0 Do", b"/Full gs " + SECRET, GROUP),
        make_state_pdf(b"/Mask gs " + SECRET),
        make_state_pdf(b"0 0 1 1 re W n " + SECRET),
        make_state_pdf(b"0 0 1 1 re W* n " + SECRET),
        make_state_pdf(b"0 0 50 50 re W n 60 60 50 50 re W n 30 600 300 100 re W n " + SECRET),
        make_state_pdf(b"50 600 0 100 re W n " + SECRET),
        make_state_pdf(b"100 600 100 100 re W n 1 0 0 rg 100 600 100 100 re f 0 g " + SECRET),
        make_state_pdf(b"/X0 Do", SECRET, FORM.replace(b"0 0 595 842", b"0 0 595 600")),
        make_state_pdf(TRIANGLE % 100 + SECRET),
        make_state_pdf(b"BT /F1 1 Tf 7 Tr 300 300 Td ( ) Tj ET 0 Tr " + SECRET),
    ],
    ids=[
        "filled",
        "outline",
        "filled with an outline",
        "over other things",
        "drawing",
        "group with a state of its own",
        "behind a mask",
        "outside",
        "outside with the other rule",
        "outside of two areas",
        "area without a width",
        "beside the area",
        "outside a drawing",
        "outside a triangle",
        "outside a letter",
    ],
)
def test_text_that_is_not_drawn_is_only_a_warning(make_library: MakeLibrary, pdf: bytes) -> None:
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen"
    warning = only(answer.warnings)
    assert (warning.code, warning.page, warning.character_count) == ("invisible_text", 1, 10)


@pytest.mark.parametrize(
    "pdf",
    [
        make_state_pdf(b"/Half gs " + SECRET),
        make_state_pdf(b"/Fill gs /Full gs " + SECRET),
        make_state_pdf(b"/Odd gs " + SECRET),
        make_state_pdf(b"q /Fill gs Q " + SECRET),
        make_state_pdf(b"/Line gs " + SECRET),
        make_state_pdf(b"/Fill gs 2 Tr " + SECRET),
        make_state_pdf(b"/Fill gs /X0 Do", b"/Full gs " + SECRET),
        make_state_pdf(b"/X0 Do " + SECRET, b"/Fill gs"),
        make_state_pdf(b"/Open gs " + SECRET),
        make_state_pdf(b"/Mask gs /NoMask gs " + SECRET),
        make_state_pdf(b"/Mask gs " + draw_text(50, 200, "secret text", 2)),
        make_state_pdf(b"q 0 0 1 1 re W n Q " + SECRET),
        make_state_pdf(b"0 0 1 1 re n " + SECRET),
        make_state_pdf(b"W n " + SECRET),
        make_state_pdf(b"0 0 m W n " + SECRET),
        make_state_pdf(b"40 630 300 30 re W n " + SECRET),
        make_state_pdf(b"W 40 630 300 30 re n " + SECRET),
        make_state_pdf(b"40 646 300 30 re W n " + SECRET),
        make_state_pdf(TRIANGLE % -300 + SECRET),
        make_state_pdf(b"/X0 Do", SECRET, FORM.replace(b"0 0 595 842", b"0 0 0 0")),
        make_state_pdf(b"/X0 Do", SECRET, FORM.replace(b"0 0 595 842", b"595 842 0 0")),
    ],
    ids=[
        "half transparent",
        "no longer transparent",
        "unknown transparency",
        "transparent before",
        "only the outline",
        "seen outline",
        "drawing with a state of its own",
        "after a transparent drawing",
        "behind an open mask",
        "after a mask",
        "tiny behind a mask",
        "outside before",
        "path that is no area",
        "area without a path",
        "area of a point",
        "inside",
        "area drawn late",
        "cut in half",
        "inside a triangle",
        "drawing without a size",
        "drawing measured from the other corner",
    ],
)
def test_text_that_is_drawn_in_part_is_offered(make_library: MakeLibrary, pdf: bytes) -> None:
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen\nsecret text"
    assert answer.warnings == ()


def test_letters_beside_a_clip_are_judged_one_by_one(make_library: MakeLibrary) -> None:
    # The area ends inside the second letter, and the next cell of the table has a text of its own.
    cell = b"q 40 600 17.5 100 re W n %b Q " % draw_text(50, 200, "Bolts")
    next_cell = draw_text(62, 200, "40")

    pdf = make_pdf(cell + next_cell)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Bo40"
    assert only(answer.warnings).character_count == 3


@pytest.mark.parametrize(
    "drawing",
    [
        # The tail of the letter reaches out of the box that the font states for it.
        b"q 40 600 100 41.5 re W n %b Q" % draw_text(50, 200, "g"),
        b"q 40 641 100 1 re W n %b Q" % draw_text(50, 200, "g"),
    ],
    ids=["tail", "strip"],
)
def test_part_of_a_letter_is_visible(make_library: MakeLibrary, drawing: bytes) -> None:
    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert read_text(answer) == "g"


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_clip_on_a_turned_page(make_library: MakeLibrary, rotation: int) -> None:
    box = b"/MediaBox [-20 -30 595 842] /CropBox [10 10 500 800] /Rotate %d" % rotation
    drawing = b"5 Ts q 100 600 200 100 re W n %b Q %b" % (SECRET, SEEN)
    pdf = make_pdf(drawing).replace(b"/MediaBox [0 0 595 842]", box)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Seen"
    assert only(answer.warnings).character_count == 10


NARROW_FONT = b"/Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /Sample >> >>"


def test_place_of_text_without_widths_proves_nothing(make_library: MakeLibrary) -> None:
    # Without the widths, every letter seems to be where the first one is.
    drawing = b"0 g %b 1 g 0 600 60 100 re f q 60 700 500 100 re W n %b Q"
    texts = SEEN, draw_text(-8, 110, "Wide")
    pdf = make_pdf(drawing % texts, resources=NARROW_FONT)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert answer.warnings == ()


GLYPHS = b"/CharProcs << /a 1005 0 R >> /Encoding << /Differences [97 /a] >> /FirstChar 97 /LastChar 97 /Widths [10] "
DRAWN_FONT = (
    b"/Type /Font /Subtype /Type3 /FontBBox [0 0 10 10] /FontMatrix [1 0 0 1 0 0] /ToUnicode 1006 0 R " + GLYPHS
)
GLYPH_NAMES = (
    b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
    b"1 beginbfchar <61> <0041> endbfchar endcmap end"
)


@pytest.mark.parametrize(
    ("font", "state", "expected"),
    [
        (b"/Resources << >>", b"/None gs", 1),
        (b"/Resources << >>", b"/Fill gs", 0),
        (b"/Resources << /ExtGState << >> >>", b"/None gs", 0),
        (b"", b"/None gs", 0),
        (b"/Resources << >>", b"0 0 0 0 re W n", 1),
        (b"/Resources << >>", b"0 0 10 10 re W n", 0),
    ],
    ids=["transparent", "seen outline", "states of its own", "states of the page", "no area", "outside"],
)
def test_drawn_glyphs_need_certain_commands(
    make_library: MakeLibrary, font: bytes, state: bytes, expected: int
) -> None:
    fonts = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> /F3 << %b %b >> >>"
    drawing = b"%b q %b BT /F3 1 Tf 50 600 Td (a) Tj ET Q" % (SEEN, state)
    glyph = make_stream(b"10 0 0 0 10 10 d1 0 5 10 4 re f")
    extra = {1005: glyph, 1006: make_stream(GLYPH_NAMES)}
    resources = fonts % (DRAWN_FONT, font) + STATES
    pdf = make_pdf(drawing, resources=resources, extra=extra)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert len(answer.warnings) == expected


def test_transparent_annotation_blocks_nothing(make_library: MakeLibrary) -> None:
    look = make_stream(b"/None gs " + SECRET, FORM + b" /Resources << /ExtGState << /None << /ca 0 >> >> >>")
    note = b"<< /Type /Annot /Subtype /FreeText /Rect [100 700 200 720] /AP << /N 1001 0 R >> >>"
    pdf = make_pdf(SEEN, page=b"/Annots [1000 0 R]", extra={1000: note, 1001: look})

    parse_as(Complete, pdf, make_library({"first": READ_ALL}))


# The font states that its letters reach far below the line, so the box of each letter is too low.
LOW_FONT = (
    b"/Font << /F1 << /Type /Font /Subtype /TrueType /BaseFont /Sample /Encoding /WinAnsiEncoding /FirstChar 39 "
    b"/LastChar 39 /Widths [300] /FontDescriptor << /Type /FontDescriptor /FontName /Sample /Flags 32 "
    b"/FontBBox [0 -500 1000 1000] /Ascent 1000 /Descent -500 /ItalicAngle 0 /CapHeight 700 /StemV 80 >> >> >>"
)


@pytest.mark.parametrize(
    "drawing",
    [
        b"q 0 0 m 600 0 l 0 1800 l h W n 0 g %b Q",
        b"0 g %b 1 g 40 630 100 17 re f",
    ],
    ids=["in a triangle", "above a cover"],
)
def test_mark_above_its_box_is_visible(make_library: MakeLibrary, drawing: bytes) -> None:
    pdf = make_pdf(drawing % draw_text(50, 200, "'"), resources=LOW_FONT)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert answer.warnings == ()


@pytest.mark.parametrize(
    "drawing",
    [
        b"40 650 100 30 re W n 2 Tr 6 w " + SECRET,
        b"40 650 100 30 re W n 1 Tr 6 w " + SECRET,
        b"40 650 100 30 re W n 2 Tr /Thick gs " + SECRET,
        b"40 650 100 30 re W n 2 Tr 6 0 0 6 0 0 cm BT /F1 1.6667 Tf 8.33 107 Td (secret text) Tj ET",
        b"2 Tr 8 w " + draw_text(50, -3, "secret text"),
    ],
    ids=["filled", "only a line", "width of a state", "width of a larger scale", "at the edge of the page"],
)
def test_thick_outline_is_visible(make_library: MakeLibrary, drawing: bytes) -> None:
    states = b"/ExtGState << /Thick << /LW 6 >> >>"

    pdf = make_pdf(drawing, resources=states)

    assert parse_as(Complete, pdf, make_library({"first": READ_ALL})).warnings == ()


def test_thin_outline_reaches_nowhere(make_library: MakeLibrary) -> None:
    pdf = make_pdf(SEEN + b"q 40 655 100 30 re W n 2 Tr 0.5 w %b Q" % SECRET)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert only(answer.warnings).character_count == 10
