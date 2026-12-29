"""Tests of the parse operation: which gaps on a line separate two words."""

from typing import TYPE_CHECKING

import pytest
from checks import parse_as, read_text
from deterministic_parser import Complete
from made_pdfs import make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary


def draw(shown: bytes, spacing: bytes = b"") -> bytes:
    """Draws the operand of `TJ`, in which a gap of -147 is as wide as 0.147 of the font size."""
    return b"BT /F1 10 Tf 50 742 Td %b [%b] TJ ET" % (spacing, shown)


# The space stands at the end of another text, and the letter after it is on the line above.
DRAWN_APART = draw(b"(Due:)") + b" BT /F1 10 Tf 50 700 Td (Next ) Tj 21.72 42 Td (5) Tj ET"


def draw_around(space: bytes) -> bytes:
    """Draws two texts 0.09 of the font size apart, with a space between them that is placed or drawn otherwise."""
    # The first text ends at 57.78.
    return b"BT /F1 10 Tf 50 742 Td (in) Tj ET BT %b ( ) Tj ET BT /F1 10 Tf 58.68 742 Td (to) Tj ET" % space


@pytest.mark.parametrize(
    ("drawing", "expected"),
    [
        (draw(b"(paid) -147 (by) -147 (card)"), "paid by card"),
        (draw(b"(paid) -141 (by) -141 (card)"), "paid by card"),
        (draw(b"(in) -138 (to)"), "into"),
        (draw(b"(BILL TO)", b"1.38 Tc"), "BILL TO"),
        (draw(b"(BILL TO)", b"0.5 Tc"), "BILL TO"),
        (draw(b"(a wide line of text)", b"9 Tw"), "a wide line of text"),
        # A space of Helvetica is 0.278 of the font size wide, so 0.148 is left of it.
        (draw(b"(a tight line of text)", b"-1.3 Tw"), "a tight line of text"),
        (draw(b"(a) -147 (w) 15 (ide) -147 (l) -30 (ine)", b"0.2 Tc"), "a wide line"),
        # The space is moved back until only a part of its width is left.
        (draw(b"(Due: ) 218 (5)"), "Due: 5"),
        (draw(b"(Due:) -60 (5)"), "Due:5"),
        (draw(b"(12 ) 238 (34)"), "1234"),
        (draw(b"(12 ) 300 (34)"), "1234"),
        (DRAWN_APART, "Due:5\nNext"),
        (draw(b"(12 ) 188 (34)"), "1234"),
        (draw_around(b"/F1 10 Tf 57.78 742 Td"), "in to"),
        (draw_around(b"/F1 10 Tf 107.78 742 Td"), "into"),
        (draw_around(b"/F1 10 Tf 57.78 700 Td"), "into"),
        (draw_around(b"/F1 50 Tf 57.78 742 Td"), "into"),
    ],
    ids=[
        "narrow",
        "just above the limit",
        "just below the limit",
        "wide letter spacing",
        "letter spacing",
        "justified and stretched",
        "justified and squeezed",
        "kerning",
        "narrow space",
        "the same gap without a space",
        "space over nearly the whole gap",
        "space under the next letter",
        "space that belongs to another text",
        "space in a number",
        "space of its own",
        "space far away",
        "space on another line",
        "space of a large font",
    ],
)
def test_words_are_apart_and_letters_are_not(make_library: MakeLibrary, drawing: bytes, expected: str) -> None:
    library = make_library({"first": 'document.data.read("text", page)'})

    answer = parse_as(Complete, make_pdf(drawing), library)

    assert read_text(answer) == expected
