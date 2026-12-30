"""Tests of the parse operation: how a block of free text such as an address is read, and what is no part of it."""

from itertools import count
from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as, read_text
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_text, make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary
    from deterministic_parser import SchemaLibrary

LABELS = 'Label("kite", "Kite code:"), Label("kiln", "Kiln day"), Label("total", "Total ()"), Label("oven", "Oven#"),'
READ = """
    from deterministic_parser.schemas.free_text import Usual, read_free_text
    kite, kiln, total, oven = document.labels
    lines = [line for each in document.pages for line in each.lines]
    was_read = read_free_text(document, "text", lines, {arguments})
    assert was_read is ("text" in document.data._stored)
"""
LINE_HEIGHT = 12


@pytest.fixture
def library(make_library: MakeLibrary) -> SchemaLibrary:
    return make_library({"first": READ.format(arguments="clear=(kite, kiln, oven)")}, labels=LABELS)


@pytest.fixture
def tolerant(make_library: MakeLibrary) -> SchemaLibrary:
    """The layout has examples of an address with one of the labels, and of a colon in brackets."""
    arguments = "clear=(kite,), usual=Usual(labels=(kiln,), has_brackets=True)"
    return make_library({"first": READ.format(arguments=arguments)}, labels=LABELS)


@pytest.fixture
def note(make_library: MakeLibrary) -> SchemaLibrary:
    """The text is a note, in which a sentence can have two of the labels."""
    arguments = "clear=(oven,), usual=Usual(in_sentences=(kite, kiln))"
    return make_library({"first": READ.format(arguments=arguments)}, labels=LABELS)


def draw_block(*lines: str) -> bytes:
    placed = zip(count(100, LINE_HEIGHT), lines, strict=False)
    return b"".join(draw_text(50, *line) for line in placed)


def read_with_warnings(library: SchemaLibrary, *lines: str) -> list[str | None]:
    """Expects that the whole block is read, and returns the lines that cause a warning."""
    answer = parse_as(Complete, make_pdf(draw_block(*lines)), library)

    assert read_text(answer) == "\n".join(lines)
    assert {warning.code for warning in answer.warnings} <= {"labelled_line_in_text"}
    return [warning.text for warning in answer.warnings]


def list_leftovers(library: SchemaLibrary, drawn: bytes) -> list[str]:
    answer = parse_as(Incomplete, make_pdf(drawn), library)
    return [leftover.text for leftover in answer.leftovers]


@pytest.mark.parametrize(
    "line",
    [
        "VAT ID: 17",
        "Fax:23",
        "Fax : 23",
        "Phone 2: 23",
        "2nd Tax ID: 5",
        "8 Lane Fax: 23",
        "8 Lane, Fax: 23",
        "c/o: Sam Fax: 23",
        "Open 10:30 Fax: 23",
        "Maple (Oak) Fax: 23",
        "Maple (Oak Fax: 23",
        "a) Fax: 23",
        "(VAT ID: 17)",
        "Maple Ltd. (Tax number: 5)",
        "Phone 2:5",
        "Phone 555:23",
        "Phone 5:234",
        "Total USD 17",
        "Total QQ-501",
        "Total, USD 7",
        "Total - USD 7",
        "Total Tools 5 Ltd",
        "(Total USD 17)",
        "Total 5",
        "- Total 17",
        "TOTAL 1234",
        "Total 5, Dock Road",
        "Total 5 Dock Road",
        "Total 5B, Dock Road",
        "Total 31-33 The Mews",
        "Total 5 Top Floor",
    ],
)
def test_unknown_label_is_read_with_a_warning(library: SchemaLibrary, line: str) -> None:
    assert read_with_warnings(library, "Maple", line, "Nowhere") == [line]


@pytest.mark.parametrize(
    "line",
    [
        "8 Invented Lane",
        "c/o: Sam",
        "C/O: Sam",
        "Open 10:30",
        "Open 9:30-10:30:15",
        "https://maple.example",
        "Total Tools Ltd",
        "(Total Tools)",
        "Total-Tools Ltd",
        "Total & Sons Ltd",
        "Total, Sam",
        "Total,Sam",
        "Total - Tools",
        "Total \u2013 Tools",
        "Total's Hut",
        "Total\u2019s Hut",
        "total@hut.example",
        "total.hut.example",
        "The total 5",
        # spell-checker:disable -- a longer word and web addresses that have a label in them
        "Akiln days",
        "(mailto:sam@maple.example)",
        "sam@kilnday.example",
        "www.kilnday.example",
        "https://kilnday.example",
        "https://kilnday17.example",
        # spell-checker:enable
    ],
)
def test_usual_line_causes_no_warning(library: SchemaLibrary, line: str) -> None:
    assert not read_with_warnings(library, "Maple", line)


@pytest.mark.parametrize(
    "line",
    [
        "Kiln day",
        "KILN DAY: 17",
        "Sam kiln day 17",
        "Kiln day as agreed",
        "Kiln day 5",
        "Kite code 5512",
        "Kite code 5, Dock Road",
        "5Kiln day 17",
        "8 Lane Kite code:17",
        "8 Lane/Kiln day 17",
        "Hut.Kiln day 17",
        "Hut@Kiln day as agreed",
        "Hut.Kite code: 17",
        "Hut.Oven# 17",
        "Hut.Oven#17",
        "Hut.Oven#: QQ-17",
        "Total",
        "TOTAL: 17",
        "Total: 17",
        "Total: 5, Dock Road",
        "Total 12345",
        "Total 61.43",
        "Total 1 700",
        "Total 6,143",
        "Total 61,43",
        "Total 61 CHF",
        "Total 61 Ft",
        "Total 5 lei",
        "Total 500 eur",
        "Total 5 Kc",
        "Total 61 €",
        "Total 61%",
        "Total 61 %",
        "Total 17 5 Dock Road",
        "Total 2031.05.08",
        "Total 8/5/2031",
        "Total 8 May 2031",
        "Total (17)",
        "Total, 17",
        "Total - 17",
        "Total, $17",
        "Total,",
        "(Total)",
        "(Total: 17)",
        "(kite code)",
    ],
)
def test_known_label_makes_the_block_a_leftover(library: SchemaLibrary, line: str) -> None:
    assert list_leftovers(library, draw_block("Maple", line)) == ["Maple", line]


@pytest.mark.parametrize("line", ["Kiln day as agreed", "Sam, kiln day 17"])
def test_tolerated_label_is_read_with_a_warning(tolerant: SchemaLibrary, line: str) -> None:
    assert read_with_warnings(tolerant, "Maple", line) == [line]


@pytest.mark.parametrize(
    ("line", "warned"),
    [
        ("Maple Ltd. (Tax number: 5)", []),
        ("(Tax number: 5)", ["(Tax number: 5)"]),
        ("Maple (Oak) Fax: 23", ["Maple (Oak) Fax: 23"]),
        ("Maple (Oak Fax: 23", ["Maple (Oak Fax: 23"]),
        ("Maple Ltd. (Kiln day 17)", ["Maple Ltd. (Kiln day 17)"]),
    ],
)
def test_colon_in_brackets_can_be_usual(tolerant: SchemaLibrary, line: str, warned: list[str]) -> None:
    assert read_with_warnings(tolerant, "Maple", line) == warned


@pytest.mark.parametrize(
    "line",
    [
        "Please quote the kite code with your transfer.",
        "Kite code by agreement: Sam",
        "Please quote kite code 17/2031 with your transfer.",
        "The kiln day is 17.",
        "See kite code17 above",
        "See kiln day2031.05.08 here",
        "See 5kiln day above",
        "Kiln day as agreed",
    ],
)
def test_label_in_a_sentence_of_a_note(note: SchemaLibrary, line: str) -> None:
    assert read_with_warnings(note, "Maple", line) == [line]


@pytest.mark.parametrize(
    "line",
    [
        "Sam, kiln day: 17",
        "Sam kiln day : 17",
        "Kite code: 17",
        "Kite code",
        "Kiln day 61.43",
        "Kiln day 2031.05.08",
        "Our oven# 17",
        "Oven 5000",
        "Oven 31-33",
    ],
)
def test_label_with_its_value_in_a_note(note: SchemaLibrary, line: str) -> None:
    assert list_leftovers(note, draw_block("Maple", line)) == ["Maple", line]


def test_longer_word_in_a_note_is_no_label(note: SchemaLibrary) -> None:
    assert not read_with_warnings(note, "The kiln days are over.", "Our kite codes")


@pytest.mark.parametrize("line", ["Kiln day", "KILN DAY: 17", "8 Lane Kite code: 17"])
def test_label_that_is_never_tolerated(tolerant: SchemaLibrary, line: str) -> None:
    assert list_leftovers(tolerant, draw_block("Maple", line)) == ["Maple", line]


@pytest.mark.parametrize(
    "extra",
    [
        # A stamp beside a line, small print below the last one, and a line that runs into another one.
        draw_text(250, 100, "Paid"),
        draw_text(50, 124, "Paid", size=6),
        draw_text(50, 118, "Paid"),
    ],
    ids=["beside", "small", "crowded"],
)
def test_text_that_does_not_belong_to_the_block(library: SchemaLibrary, extra: bytes) -> None:
    leftovers = list_leftovers(library, draw_block("Maple", "8 Lane") + extra)

    assert sorted(leftovers) == ["8 Lane", "Maple", "Paid"]


def test_block_over_two_pages(library: SchemaLibrary) -> None:
    pdf = make_pdf(draw_block("Maple"), draw_block("Fax: 23"))
    answer = parse_as(Complete, pdf, library)

    assert read_text(answer) == "Maple\nFax: 23"
    assert only(answer.warnings).page == 2


def test_empty_block_is_read(make_library: MakeLibrary) -> None:
    body = """
        from deterministic_parser.schemas.free_text import read_free_text
        assert read_free_text(document, "text", [], clear=())
        document.data.read("text", page)
    """

    library = make_library({"first": body})
    parse_as(Complete, make_pdf(draw_block("Maple")), library)
