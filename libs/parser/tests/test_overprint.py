"""Tests of the parse operation: a letter that is drawn twice for a bold look counts once, and real letters stay."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_lines, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
TEXT = "Balloon 11.00"
LETTER = draw_text(50, 100, "T")
LETTER_BY_LETTER = b"BT /F1 10 Tf 50 742 Td (o) Tj 0.3 0 Td (o) Tj 5.3 0 Td (o) Tj 0.3 0 Td (o) Tj ET"
BOTHER = draw_text(50, 100, "Bother")
BOLD = draw_text(50, 100, TEXT)
LOST = "\N{REPLACEMENT CHARACTER}"
HELVETICA = b"/F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
NO_WIDTHS = b"/F2 << /Type /Font /Subtype /TrueType /BaseFont /Sample >>"
SOME_WIDTHS = b"/F2 << /Type /Font /Subtype /TrueType /BaseFont /Sample /FirstChar 65 /LastChar 66 /Widths [600 600] >>"
COURIER = b"/F2 << /Type /Font /Subtype /Type1 /BaseFont /Courier >>"
# The code A is a ligature as three letters, B is the one character for it, and C is an accent without a width.
LIGATURES = (
    b"/F2 << /Type /Font /Subtype /Type1 /BaseFont /Sample /ToUnicode 1000 0 R /FirstChar 65 /Widths [800 800 0] >>"
)
LIGATURE_NAMES = make_stream(
    b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
    b"3 beginbfchar <41> <006600660069> <42> <FB03> <43> <0301> endbfchar endcmap end"
)
# An image of 16 bytes, one of which looks like the end of the image, so that what follows it is lost.
INLINE_IMAGE = b" q 9 0 0 9 300 300 cm BI /W 4 /H 4 /BPC 8 /CS /G ID abc EI (defghijk EI Q "


def draw_twice(text: str, right: float, down: float = 0, size: float = 10) -> bytes:
    first = draw_text(50, 100, text, size)
    return first + draw_text(50 + right, 100 + down, text, size)


def make_font_pdf(font: bytes, drawing: bytes) -> bytes:
    """Makes a PDF with a second font, F2."""
    fonts = b"/Font << %b %b >>" % (HELVETICA, font)
    return make_pdf(drawing, resources=fonts, extra={1000: LIGATURE_NAMES})


def with_second_font(drawing: bytes) -> bytes:
    return drawing.replace(b"/F1", b"/F2")


@pytest.mark.parametrize(
    ("drawing", "text", "number"),
    [
        (draw_twice(TEXT, 0), TEXT, 12),
        (draw_twice(TEXT, 0.3), TEXT, 12),
        (draw_twice(TEXT, -0.3), TEXT, 12),
        (draw_twice(TEXT, 0.5, -0.3), TEXT, 12),
        (draw_twice(TEXT, 1, 1), TEXT, 12),
        (draw_twice(TEXT, 0.06, size=2), TEXT, 12),
        (draw_twice(TEXT, 2, 2, size=40), TEXT, 12),
        (draw_twice("illl. |", 0.5), "illl. |", 6),
        (draw_twice(TEXT, 0.2) + draw_twice(TEXT, 0.4), TEXT, 36),
        (draw_twice("l", 0.3), "l", 1),
        (LETTER_BY_LETTER, "oo", 2),
        (b"0.8 g %b 0 g %b" % (draw_text(51, 101, TEXT), BOLD), TEXT, 12),
        (BOTHER + draw_text(56.67, 100, "other"), "Bother", 5),
        (BOLD + b"2 Tr " + BOLD, TEXT, 12),
    ],
    ids=[
        "same place",
        "right",
        "left",
        "right and up",
        "shadow",
        "small",
        "large",
        "narrow letters",
        "four times",
        "one letter",
        "letter by letter",
        "grey shadow",
        "part of a word",
        "outline",
    ],
)
def test_letter_drawn_twice_counts_once(make_library: MakeLibrary, drawing: bytes, text: str, number: int) -> None:
    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert read_text(answer) == text
    warning = only(answer.warnings)
    assert (warning.code, warning.page, warning.character_count) == ("repeated_text", 1, number)


@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_letter_drawn_twice_on_a_turned_page(make_library: MakeLibrary, rotation: int) -> None:
    turned = b"/MediaBox [-20 -30 595 842] /CropBox [20 20 500 800] /Rotate %d" % rotation
    pdf = make_pdf(draw_twice(TEXT, 0.3)).replace(b"/MediaBox [0 0 595 842]", turned)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == TEXT


@pytest.mark.parametrize(
    "drawing",
    [
        draw_lines(TEXT, "illlllllliii", "1111 .... llll ||||"),
        draw_text(50, 100, TEXT, 2),
        draw_text(50, 100, "illlllllliii 0000 ....", 0.5),
        b"BT /F1 10 Tf -1 Tc 50 742 Td (illl 1111 00) Tj ET",
        b"BT /F1 10 Tf 40 Tz 50 742 Td (illl 1111 00) Tj ET",
        b"BT /F1 10 Tf 50 742 Td [(l) 90 (l) 90 (l) 140 (0) 140 (0)] TJ ET",
        b"BT /F1 10 Tf 50 742 Td (l) Tj (l) Tj (l) Tj ET",
        b"BT /F1 10 Tf 50 742 Td (l) Tj 1.5 0 Td (l) Tj 1.5 0 Td (l) Tj ET",
        b"BT /F1 10 Tf 50 742 Td 4 Ts (1) Tj 556 0 Td ET BT /F1 10 Tf 50 742 Td -4 Ts (1) Tj ET",
        draw_text(50, 100, "0.00") + draw_text(50, 109, "0.00"),
    ],
    ids=[
        "narrow",
        "small",
        "tiny",
        "tight",
        "condensed",
        "tight kerning",
        "one by one",
        "tight one by one",
        "fraction",
        "rows",
    ],
)
def test_real_neighbours_stay(make_library: MakeLibrary, drawing: bytes) -> None:
    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert answer.warnings == ()


@pytest.mark.parametrize(
    ("pdf", "number"),
    [
        (make_pdf(draw_twice("Total", 1.5, 1.5)), 5),
        (make_pdf(b"BT /F1 10 Tf -2 Tc 50 742 Td (Hall) Tj ET"), 1),
        (make_pdf(b"BT /F1 10 Tf 50 742 Td [(T) 590 (T)] TJ ET"), 1),
        (make_pdf(draw_twice("l", 0.8)), 1),
        (make_pdf(draw_twice("illlllllliii", 2)), 12),
        (make_pdf(draw_twice("illl", 0.3, size=2)), 4),
        (make_pdf(b"%b BT /F1 10 Tf 0.1 Tc 50 742 Td (Balloon 11.00) Tj ET" % BOLD), 12),
        (make_pdf(BOTHER + draw_text(50, 100, "Brother")), 7),
        (make_pdf(LETTER + draw_text(50, 100, "T", 10.5)), 1),
        (make_font_pdf(COURIER, LETTER + with_second_font(LETTER)), 1),
        (make_font_pdf(NO_WIDTHS, with_second_font(draw_twice("Total", 0.3))), 5),
    ],
    ids=[
        "wide shadow",
        "letters on top of each other",
        "moved back",
        "half a letter",
        "narrow letters on their neighbours",
        "narrow shadow",
        "wider spacing",
        "two texts",
        "another size",
        "another font",
        "no widths",
    ],
)
def test_doubtful_repetition_is_a_leftover(make_library: MakeLibrary, pdf: bytes, number: int) -> None:
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.failure is None
    texts = [leftover.text for leftover in answer.leftovers]
    assert len(texts) - texts.count(LOST * 4) >= number
    assert answer.warnings == ()


@pytest.mark.parametrize(
    ("font", "text"),
    [
        (NO_WIDTHS, TEXT),
        (SOME_WIDTHS, "Balloon11.00"),
    ],
    ids=["none", "some"],
)
def test_letters_without_widths_are_no_repetition(make_library: MakeLibrary, font: bytes, text: str) -> None:
    pdf = make_font_pdf(font, with_second_font(draw_text(50, 100, TEXT)))

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == text
    assert answer.warnings == ()


@pytest.mark.parametrize("font", [NO_WIDTHS, SOME_WIDTHS], ids=["none", "some"])
def test_loss_beside_letters_without_widths(make_library: MakeLibrary, font: bytes) -> None:
    text = with_second_font(draw_text(50, 300, TEXT))
    pdf = make_font_pdf(font, text + INLINE_IMAGE + draw_lines("Total 99"))

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert only(answer.leftovers).text == LOST * 7


@pytest.mark.parametrize("ligature", ["A", "B"], ids=["letters", "one character"])
@pytest.mark.parametrize("shift", [0, 0.3], ids=["same place", "shifted"])
def test_ligature_drawn_twice_hides_no_loss(make_library: MakeLibrary, ligature: str, shift: float) -> None:
    drawing = with_second_font(draw_twice(ligature * 3, shift))
    whole = make_font_pdf(LIGATURES, drawing)
    broken = make_font_pdf(LIGATURES, drawing + INLINE_IMAGE + draw_lines("Total 99"))
    library = make_library({"first": READ_ALL})

    complete = parse_as(Complete, whole, library)
    incomplete = parse_as(Incomplete, broken, library)

    assert only(complete.warnings).character_count == 3
    assert only(incomplete.leftovers).text == LOST * 7


def test_accent_drawn_twice_counts_once(make_library: MakeLibrary) -> None:
    pdf = make_font_pdf(LIGATURES, with_second_font(draw_twice("AC", 0.3)))

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "ffi\N{COMBINING ACUTE ACCENT}"


def test_letter_over_one_that_cannot_be_seen_is_read(make_library: MakeLibrary) -> None:
    pdf = make_pdf(b"3 Tr %b 0 Tr %b" % (BOLD, BOLD))

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == TEXT
    assert only(answer.warnings).code == "invisible_text"


def test_text_and_amount_drawn_twice_are_claimed_once(make_library: MakeLibrary) -> None:
    body = """
        document.fixed_text(page, "Total")
        document.data.read("total", page.search(r"[0-9.]+"), convert=Decimal)
    """
    pdf = make_pdf(draw_twice("Total 11.00", 0.3))

    data = parse_as(Complete, pdf, make_library({"first": body})).data

    assert str(data.model_dump()["total"]) == "11.00"


def test_hyphen_at_the_end_of_a_line_is_compared(make_library: MakeLibrary) -> None:
    # PDFium has another code for a hyphen that splits a word.
    next_line = draw_text(50, 112, "side")
    pdf = make_pdf(draw_twice("out-", 0.3) + next_line)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "out-\nside"


# The letters are 7 units high in a space of 100, so a size of 100 points draws them 7 points high.
DRAWN_DIGITS = (
    b"/F2 << /Type /Font /Subtype /Type3 /FontBBox [0 0 %b] /FontMatrix [.01 0 0 .01 0 0] /ToUnicode 1001 0 R "
    b"/CharProcs << /a 1002 0 R >> /Encoding << /Differences [49 /a /a /a] >> /FirstChar 49 /Widths [6 6 6] "
    b"/Resources << >> >>"
)
DIGIT_NAMES = make_stream(
    b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
    b"1 beginbfrange <31> <33> <0031> endbfrange endcmap end"
)


def make_drawn_pdf(drawing: bytes, box: bytes = b"6 7") -> bytes:
    fonts = b"/Font << %b %b >>" % (HELVETICA, DRAWN_DIGITS % box)
    extra = {1001: DIGIT_NAMES, 1002: make_stream(b"6 0 0 0 6 7 d1 0 0 5 7 re f")}
    return make_pdf(with_second_font(drawing), resources=fonts, extra=extra)


@pytest.mark.parametrize("box", [b"6 7", b"0 0"], ids=["stated height", "no height"])
@pytest.mark.parametrize("distance", [8, 9.5])
def test_rows_of_drawn_letters_stay(make_library: MakeLibrary, box: bytes, distance: float) -> None:
    next_row = draw_text(50, 100 + distance, "123", 100)
    pdf = make_drawn_pdf(draw_text(50, 100, "123", 100) + next_row, box)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "123\n123"
    assert answer.warnings == ()


def test_drawn_letters_are_never_a_certain_repetition(make_library: MakeLibrary) -> None:
    pdf = make_drawn_pdf(draw_twice("123", 0.3, size=100))

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert [leftover.text for leftover in answer.leftovers] == ["1", "2", "3"]


@pytest.mark.parametrize("text", ["0.00", "11.00", "1.01", "BB", "llama"])
def test_first_letter_without_a_width_may_occur_again(make_library: MakeLibrary, text: str) -> None:
    pdf = make_font_pdf(NO_WIDTHS, with_second_font(draw_text(50, 300, text)))

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == text


def test_many_letters_at_one_place_take_little_time(make_library: MakeLibrary) -> None:
    # Letters of one string never repeat each other for certain, so all of them stay in question.
    pile = b"BT /F1 10 Tf -5.56 Tc 50 742 Td (%b) Tj ET" % (b"0" * 40_000)

    answer = parse_as(Incomplete, make_pdf(pile), make_library({"first": READ_ALL}))

    assert answer.failure is None


def test_rows_of_flat_marks_are_no_repetition(make_library: MakeLibrary) -> None:
    # Two lines of dashes are close to each other, but further away than the dashes are high.
    pdf = make_pdf(draw_twice("-----", 0, 0.9))

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.warnings == ()
    assert len(answer.leftovers) == 5
