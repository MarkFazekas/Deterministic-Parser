"""Tests of the parse operation: distances are measured by the letters, whatever size their font states."""

from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import parse_as, read_text
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_lines, draw_text, make_pdf, make_stream

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
LOST = "\N{REPLACEMENT CHARACTER}"
# An image of 16 bytes, one of which looks like the end of the image, so that the seven letters after it are lost.
LOST_TEXT = b" q 9 0 0 9 300 300 cm BI /W 4 /H 4 /BPC 8 /CS /G ID abc EI (defghijk EI Q " + draw_lines("Total 99")
HELVETICA = b"/F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
STATED_WIDTHS = b"/Encoding /WinAnsiEncoding /FirstChar 32 /LastChar 126 /Widths [%b]"
# It draws every character from the space to the "9" as a block of 5 to 7 units in a space of 6.
DRAWN_FONT = (
    b"/F2 << /Type /Font /Subtype /Type3 /FontBBox [%b] /FontMatrix [%b 0 0 %b 0 0] /ToUnicode 1000 0 R "
    b"/CharProcs << /a 1001 0 R >> /Encoding << /Differences [32 %b] >> /FirstChar 32 /LastChar 57 /Widths [%b] "
    b"/Resources << >> >>"
)
NAMES = (
    b"/CIDInit /ProcSet findresource begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
    b"1 beginbfrange %b <%b> endbfrange endcmap end"
)
DIGIT_NAMES = make_stream(NAMES % (b"<20> <39>", b"0020"))
# The first of the letters that a font has instead of the digits.
SCRIPTS = MappingProxyType(
    {
        "digit": b"0660",
        "letter": b"0410",
        "square": b"4E00",
        "accent": b"0100",
        "Hebrew": b"05D0",
        "joined letters": b"0641",
        "Thai": b"0E01",
        "letters below a line": b"0915",
    }
)
BOXES = MappingProxyType({"right box": b"0 0 6 7", "small box": b"0 0 .1 .1", "empty box": b"0 0 0 0"})

BOLD_BOXES = MappingProxyType({"empty": b"0 0 0 0", "low": b"0 0 6 7", "high": b"0 -2 6 12"})


def make_font_pdf(drawing: bytes, width: float = 0, first_letter: bytes = b"0031") -> bytes:
    """Makes a PDF with a second font, F2, that states the same width for each letter, or none at all.

    The width is in thousandths of the font size. The digits from the 1 to the 9 can be other letters.
    """
    same_widths = b"%g " % width * 95
    widths = STATED_WIDTHS % same_widths if width else b""
    font = b"/F2 << /Type /Font /Subtype /TrueType /BaseFont /Sample /ToUnicode 1000 0 R %b >>" % widths
    names = {1000: make_stream(NAMES % (b"<31> <39>", first_letter))}
    return make_pdf(drawing, resources=b"/Font << %b >>" % (HELVETICA + font), extra=names)


def make_drawn_pdf(drawing: bytes, box: bytes, scale: bytes, letter_box: bytes = b"0 -2 6 8") -> bytes:
    """Makes a PDF with a second font, F2, that draws its letters with commands."""
    names, widths = b"/a " * 26, b"6 " * 26
    fonts = HELVETICA + DRAWN_FONT % (box, scale, scale, names, widths)
    commands = b"6 0 %b d1 0 0 5 7 re f" % letter_box
    extra = {1000: DIGIT_NAMES, 1001: make_stream(commands)}
    return make_pdf(drawing, resources=b"/Font << %b >>" % fonts, extra=extra)


def draw_second(left: float, baseline: float, text: str, size: float) -> bytes:
    return draw_text(left, baseline, text, size).replace(b"/F1", b"/F2")


def draw_rows(text: str, other: str, distance: float, size: float) -> bytes:
    first = draw_second(50, 300, text, size)
    return first + draw_second(50, 300 + distance, other, size)


@pytest.mark.parametrize("distance", [9.5, 12, 30])
def test_rows_stay_apart_at_a_large_stated_size(make_library: MakeLibrary, distance: float) -> None:
    rows = draw_rows("1234.50", "9876.10", distance, 100)
    library = make_library({"first": READ_ALL})

    for pdf in (make_font_pdf(rows, 60), make_drawn_pdf(rows, b"0 0 100 100", b".01")):
        answer = parse_as(Complete, pdf, library)

        assert read_text(answer) == "1234.50\n9876.10"
        assert answer.warnings == ()


@pytest.mark.parametrize("first_letter", SCRIPTS.values(), ids=SCRIPTS.keys())
def test_rows_of_other_scripts_stay_apart(make_library: MakeLibrary, first_letter: bytes) -> None:
    pdf = make_font_pdf(draw_rows("123", "456", 12, 100), 60, first_letter)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    lines = str(read_text(answer)).split("\n")
    assert list(map(len, lines)) == [3, 3]


def test_turned_rows_stay_apart(make_library: MakeLibrary) -> None:
    row = b"BT /F2 100 Tf 0 1 -1 0 %d 400 Tm (%b) Tj ET "

    first = row % (200, b"1234.50")
    pdf = make_font_pdf(first + row % (212, b"9876.10"), 60)
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "1234.50\n9876.10"


@pytest.mark.parametrize(
    ("text", "expected"),
    [("12 34", ["12 34"]), ("12   34", ["12", "34"])],
    ids=["words", "cells"],
)
def test_gaps_are_found_at_a_large_stated_size(make_library: MakeLibrary, text: str, expected: list[str]) -> None:
    body = 'for cell in page.cells: document.data.add_row("rows").read("text", cell)'

    pdf = make_font_pdf(draw_second(50, 300, text, 100), 60)
    answer = parse_as(Complete, pdf, make_library({"first": body}))

    rows = answer.data.model_dump()["rows"]
    assert [row["text"] for row in rows] == expected


def test_overlap_is_found_at_a_large_stated_size(make_library: MakeLibrary) -> None:
    first = draw_second(50, 300, "1234", 100)
    second = draw_second(70, 300, "9876", 100)

    pdf = make_font_pdf(first + second, 60)
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.failure is None


def test_equal_texts_that_overlap_are_mixed(make_library: MakeLibrary) -> None:
    drawing = draw_text(50, 300, "1234") + draw_text(50, 303, "1234")

    answer = parse_as(Incomplete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert answer.failure is None


def test_overlap_of_condensed_letters_is_found(make_library: MakeLibrary) -> None:
    # The digits are 2.2 points wide, and the second amount starts 1.8 points before the end of the first one.
    first = draw_text(50, 300, "1234")
    second = draw_text(57.1, 300, "9876")

    pdf = make_pdf(b"40 Tz " + first + second)
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.failure is None


def test_word_gaps_of_condensed_letters_are_found(make_library: MakeLibrary) -> None:
    pdf = make_pdf(b"40 Tz " + draw_text(50, 300, "Bill 12 of 34"))

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "Bill 12 of 34"


@pytest.mark.parametrize("box", BOXES.values(), ids=BOXES.keys())
def test_spaced_letters_are_one_word_at_a_small_size(make_library: MakeLibrary, box: bytes) -> None:
    drawing = b"0.5 Tc " + draw_second(50, 300, "1234.50", 1)
    library = make_library({"first": READ_ALL})

    for pdf in (make_font_pdf(drawing, 6000), make_drawn_pdf(drawing, box, b"1")):
        assert read_text(parse_as(Complete, pdf, library)) == "1234.50"


@pytest.mark.parametrize("size", [100, 1], ids=["too large", "too small"])
def test_text_lies_where_its_letters_are(make_library: MakeLibrary, size: float) -> None:
    body = """
        document.data.read("text", page.within(top=290, bottom=302))
        assert 285 < page.top < 295 and 299 < page.bottom < 305
    """

    pdf = make_font_pdf(draw_second(50, 300, "1234.50", size), 6000 / size)
    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == "1234.50"


@pytest.mark.parametrize("box", BOLD_BOXES.values(), ids=BOLD_BOXES.keys())
@pytest.mark.parametrize("digits", ["0", "1234.50", "..."])
def test_bold_letters_have_the_size_of_the_others(make_library: MakeLibrary, box: bytes, digits: str) -> None:
    # Browsers draw bold letters with commands if there is no bold font, and they state an empty box.
    body = """
        regular, bold = page.lines
        assert round(regular.size, 6) == round(bold.size, 6) == 10
        document.data.read("text", page)
    """
    regular = draw_text(50, 300, digits)
    drawing = regular + draw_second(50, 320, digits, 10)

    pdf = make_drawn_pdf(drawing, box, b".1")
    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == f"{digits}\n{digits}"


@pytest.mark.parametrize("mark", [".", "-"])
def test_low_mark_does_not_split_its_line(make_library: MakeLibrary, mark: str) -> None:
    # The box of the font is as low as its only letter, and the mark lies a little lower than the text beside it.
    text = draw_text(50, 300, "12") + draw_text(67.12, 300, "50")

    drawing = text + draw_second(61.12, 301, mark, 1)
    pdf = make_drawn_pdf(drawing, b"0 0 2 1", b"1")
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == f"12{mark}50"


@pytest.mark.parametrize(
    ("distance", "letter_box"),
    [
        (3, b"0 -2 6 8"),
        (6, b"0 -2 6 8"),
        (8, b"0 -2 6 8"),
        (9, b"0 -2 6 8"),
        (20, b"-20 -30 60 40"),
    ],
    ids=["3", "6", "8", "9", "letters with large boxes"],
)
def test_equal_rows_of_drawn_letters_hide_no_loss(
    make_library: MakeLibrary, distance: float, letter_box: bytes
) -> None:
    row = "12345123451234512345"
    rows = draw_rows(row, row, distance, 1)

    pdf = make_drawn_pdf(rows + LOST_TEXT, b"0 -2 6 8", b"1", letter_box)
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.leftovers[-1].text == LOST * 7


@pytest.mark.parametrize("distance", [8, 9, 9.5, 10, 12])
def test_equal_rows_without_widths_hide_no_loss(make_library: MakeLibrary, distance: float) -> None:
    row = "payment received thank you very much"
    rows = draw_rows(row, row, distance, 10)
    library = make_library({"first": READ_ALL})

    answer = parse_as(Incomplete, make_font_pdf(rows + LOST_TEXT), library)

    assert answer.leftovers[-1].text == LOST * 7
    whole = parse_as(Complete, make_font_pdf(rows), library)
    assert read_text(whole) == f"{row}\n{row}"
