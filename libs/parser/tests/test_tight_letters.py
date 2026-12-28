"""Tests of the parse operation: letters that are set tightly are read, and texts printed over each other are not."""

from typing import TYPE_CHECKING

import pytest
from checks import parse_as, read_text
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_text, make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'


PAIRS = (
    ("calendar", 225, ".example"),
    ("T", 250, "."),
    ("P", 250, ", 7"),
    ("7", 230, ".50"),
    ("T", 230, "o"),
    ("F", 230, "."),
    ("A", 467, "."),
)


def make_tight_pdf(before: str, distance: int, after: str, page: bytes = b"") -> bytes:
    """Moves the second text back over the first one, in thousandths of the font size."""
    drawing = f"BT /F1 8 Tf 50 742 Td [({before}) {distance} ({after})] TJ ET"
    return make_pdf(drawing.encode(), page=page)


@pytest.mark.parametrize(("before", "distance", "after"), PAIRS)
def test_tight_letters_are_read(make_library: MakeLibrary, before: str, distance: int, after: str) -> None:
    pdf = make_tight_pdf(before, distance, after)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == before + after


@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_tight_letters_are_read_on_a_turned_page(make_library: MakeLibrary, rotation: int) -> None:
    page = b"/CropBox [20 20 500 800] /Rotate %d" % rotation
    pdf = make_tight_pdf(*PAIRS[0], page)

    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "calendar.example"


def test_letters_of_separate_strings_are_read(make_library: MakeLibrary) -> None:
    # The browser starts anew after each letter that it moves. The "r" is 2.66 points wide.
    first = draw_text(50, 100, "r", 8)

    pdf = make_pdf(first + draw_text(50.86, 100, ".example", 8))
    answer = parse_as(Complete, pdf, make_library({"first": READ_ALL}))

    assert read_text(answer) == "r.example"


OVER_EACH_OTHER = (
    ("8", 230, ".50"),
    ("12", 300, "34"),
    ("0", 400, "."),
    ("r", 300, "n"),
    ("e", 456, "i"),
    ("note", 296, "in"),
    ("O", 560, "-"),
)


@pytest.mark.parametrize(("before", "distance", "after"), OVER_EACH_OTHER)
def test_letters_over_each_other_are_leftovers(
    make_library: MakeLibrary, before: str, distance: int, after: str
) -> None:
    pdf = make_tight_pdf(before, distance, after)

    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.failure is None


def draw_white_over_black(left: float, black: str, white: str) -> bytes:
    first = b"0 g " + draw_text(left, 300, black)
    return first + b"1 g " + draw_text(left + 1, 300, white)


def test_letters_of_two_colours_are_not_set_tightly(make_library: MakeLibrary) -> None:
    drawing = draw_white_over_black(50, "T", "M")

    pdf = make_pdf(drawing + draw_white_over_black(59, "V", "W"))
    answer = parse_as(Incomplete, pdf, make_library({"first": READ_ALL}))

    assert answer.failure is None


def test_many_letters_over_each_other_take_little_time(make_library: MakeLibrary) -> None:
    pile = b"BT /F1 10 Tf -3 Tc 50 742 Td (%b) Tj ET" % (b"12" * 5000)

    answer = parse_as(Incomplete, make_pdf(pile), make_library({"first": READ_ALL}))

    assert answer.failure is None
