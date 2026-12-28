"""Tests of the parse operation: how a schema tells one text from several, and puts texts together."""

from typing import TYPE_CHECKING

import pytest
from checks import parse_as, read_text
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_lines, draw_text, make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
WORDS = draw_text(50, 100, "Pay once")
# In Helvetica, "Pay" ends at 67.23 and "once" starts at 70.01.
SMALL_IN_THE_GAP = WORDS + draw_text(67.5, 100, "5", 4)

HEADER = draw_text(50, 80, "Terms") + draw_text(200, 80, "Total")
READ_TABLE = """
    header, line = page.lines
    document.fixed_text(header, "Terms Total")
    document.data.read("text", Columns(header, "text", "total").split(line)["text"])
"""


def test_parts_of_another_page_are_refused(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_lines("Some words"), draw_lines("Other text"))
    body = 'document.data.read("text", page.pick(document.pages[1].lines))'

    answer = parse_as(Incomplete, pdf, make_library({"first": body}))

    assert answer.failure == 'SchemaError: "Other text" is on page 2 and cannot be picked from page 1'
    assert answer.data == {}


def test_nothing_of_another_page_can_be_picked(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_lines("Some words"), draw_lines("Other text"))
    body = """
        nothing = document.pages[1].within(top=500)
        document.data.read("text", page.pick((page, nothing)), document.pages[1])
    """

    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == "Some words\nOther text"


def test_same_characters_are_equal(make_library: MakeLibrary) -> None:
    pdf = make_pdf(draw_lines("Total", "Total"), draw_lines("Total", "Total"))
    body = """
        first, second = page.lines
        assert first == page.within(bottom=second.top)
        assert first in (second, page.pick([first]))
        assert len({first, page.pick([first]), second}) == 2
        assert page == page.pick(page.lines)
        assert first != second
        assert first != document.pages[1].lines[0]
        assert first != "Total"
        document.data.read("text", *document.pages)
    """

    parse_as(Complete, pdf, make_library({"first": body}))


@pytest.mark.parametrize(
    ("drawing", "is_single"),
    [
        (WORDS, True),
        (draw_text(50, 100, "Pay   once"), True),
        (WORDS + draw_text(95, 100, "now", 9.8), True),
        (WORDS + draw_text(95, 100, "now", 9), False),
        (SMALL_IN_THE_GAP, False),
        (draw_text(50, 100, "x") + draw_text(56, 98, "2"), False),
        (draw_text(50, 100, "x") + draw_text(56, 102, "2"), False),
        (WORDS + draw_text(120, 100, "now"), False),
        (draw_lines("Pay", "once"), False),
        (b"BT /F1 10 Tf 0 1 -1 0 50 400 Tm (Pay once) Tj ET", True),
    ],
    ids=[
        "words",
        "three spaces",
        "nearly the same size",
        "another size",
        "small print in a gap",
        "raised",
        "lowered",
        "wide gap",
        "two lines",
        "upwards",
    ],
)
def test_single_text(make_library: MakeLibrary, drawing: bytes, *, is_single: bool) -> None:
    body = f"assert page.is_single is {is_single}\n{READ_ALL}"

    parse_as(Complete, make_pdf(drawing), make_library({"first": body}))


def test_no_character_is_no_single_text(make_library: MakeLibrary) -> None:
    body = f"assert not page.within(top=500).is_single\n{READ_ALL}"

    parse_as(Complete, make_pdf(WORDS), make_library({"first": body}))


@pytest.mark.parametrize(
    ("drawing", "body"),
    [
        (SMALL_IN_THE_GAP, 'document.data.read("text", *page.take_column_lines(left=50))'),
        (HEADER + SMALL_IN_THE_GAP, READ_TABLE),
    ],
    ids=["column", "table"],
)
def test_value_with_small_print_is_a_leftover(make_library: MakeLibrary, drawing: bytes, body: str) -> None:
    answer = parse_as(Incomplete, make_pdf(drawing), make_library({"first": body}))

    assert answer.failure is None
    assert [leftover.text for leftover in answer.leftovers] == ["Pay5once"]


# In Helvetica, "Steel box" is 42.24 wide and "12.50" is 25.02 wide.
@pytest.mark.parametrize(
    ("cut", "gap", "expected"),
    [
        ("cut_before(100)", 4.5, ("Steel box", "12.50")),
        ("cut_before(100)", 2.8, ("", "")),
        ("cut_before(106)", 4.5, ("", "")),
        ("cut_before(40)", 4.5, ("", "Steel box 12.50")),
        ("cut_before(200)", 4.5, ("Steel box 12.50", "")),
        ("cut_after(95.5)", 4.5, ("Steel box", "12.50")),
        ("cut_after(97.2)", 2.8, ("", "")),
        ("cut_after(90)", 4.5, ("", "")),
    ],
    ids=[
        "left edge",
        "word gap at the left edge",
        "left edge in a text",
        "nothing left",
        "nothing right",
        "right edge",
        "word gap at the right edge",
        "right edge in a text",
    ],
)
def test_line_is_cut_at_the_edge_of_a_column(
    make_library: MakeLibrary, cut: str, gap: float, expected: tuple[str, str]
) -> None:
    text = draw_text(100 - gap - 42.24, 100, "Steel box")
    body = f"""
        assert len(page.cells) == 1
        before, after = page.{cut}
        assert (before.text, after.text) == {expected}
        {READ_ALL}
    """

    pdf = make_pdf(text + draw_text(100, 100, "12.50"))
    parse_as(Complete, pdf, make_library({"first": body}))


def test_each_line_is_cut_on_its_own(make_library: MakeLibrary) -> None:
    drawing = draw_lines("Steel box", "A text across the edge", "Cushion") + draw_lines("12.50", left=100)
    body = """
        before, after = page.cut_before(100)
        assert after.text == "12.50"
        document.data.read("text", before)
        document.variable_text("numbers", after)
    """

    answer = parse_as(Incomplete, make_pdf(drawing), make_library({"first": body}))

    assert answer.data == {"text": "Steel box\nCushion"}
    assert [leftover.text for leftover in answer.leftovers] == ["A text across the edge"]


def test_large_text_beside_a_column_is_cut(make_library: MakeLibrary) -> None:
    # The gap of 5 points is as wide as one between two words of the large text.
    title = draw_text(50, 100, "Bill", 20)
    body = """
        title, amount = page.cut_before(87.23)
        document.variable_text("title", title)
        document.data.read("text", amount)
    """

    pdf = make_pdf(title + draw_text(87.23, 100, "12.50"))
    answer = parse_as(Complete, pdf, make_library({"first": body}))

    assert read_text(answer) == "12.50"


@pytest.mark.parametrize(
    ("printed", "is_foreign"),
    [
        (("Number", "Sum"), True),
        (("Description", "TOTAL:"), True),
        (("Number", "due date:"), False),
        (("Number", "The due date"), True),
        ((), False),
    ],
    ids=["unknown", "in several languages", "one is known", "in a sentence", "no text"],
)
def test_language_of_the_document(make_library: MakeLibrary, printed: tuple[str, ...], *, is_foreign: bool) -> None:
    labels = 'Label("due date", "Due date"), Label("total", "Total"), Label("text", "Description")'
    body = f"""
        possible = [line for line in page.lines if line.text != "End"]
        assert document.is_foreign(possible) is {is_foreign}
        {READ_ALL}
    """

    pdf = make_pdf(draw_lines(*printed, "End"))
    parse_as(Complete, pdf, make_library({"first": body}, labels=labels))


# In Helvetica, the label ends at 85.57, and the digit is 5.56 wide.
LABEL_AND_VALUE = draw_text(50, 100, "VAT ID: ZZ31")
DIGIT_IN_THE_GAP = draw_text(84.17, 100, "7")


@pytest.mark.parametrize(
    "drawing",
    [LABEL_AND_VALUE + DIGIT_IN_THE_GAP, DIGIT_IN_THE_GAP + LABEL_AND_VALUE],
    ids=["drawn later", "drawn first"],
)
def test_digit_over_a_word_gap_is_a_leftover(make_library: MakeLibrary, drawing: bytes) -> None:
    answer = parse_as(Incomplete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert answer.data == {}
    assert [leftover.text for leftover in answer.leftovers] == ["VAT ID:7ZZ31"]


def test_tight_letters_in_their_order_are_one_text(make_library: MakeLibrary) -> None:
    # Each letter covers 1.3 points of the next one, which is less than a clear overlap.
    drawing = b"BT /F1 10 Tf 50 742 Td [(A) 130 (W) 130 (A) 130 (Y)] TJ ET"

    answer = parse_as(Complete, make_pdf(drawing), make_library({"first": READ_ALL}))

    assert read_text(answer) == "AWAY"


INLINE_LABELS = 'Label("order", "Order"), Label("order number", "Order no:"), Label("phone", "Phone:", "Tel.")'


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Order no: 17", ("order number", "Order no:", "17")),
        ("Order 17", ("order", "Order", "17")),
        ("Phone:", ("phone", "Phone:", "")),
        ("Order no: 17 Phone: 23", ("order number", "Order no:", "None")),
        ("Order no: 17 Tel. 23", ("order number", "Order no:", "None")),
        ("Order no: Phone:", ("order number", "Order no:", "None")),
        ("Order no: 17 Microphone: 23", ("order number", "Order no:", "17 Microphone: 23")),
        ("Order no: 17      23", ("order number", "Order no:", "None")),
    ],
    ids=[
        "value",
        "shorter label",
        "no value",
        "second label",
        "another wording",
        "label as the value",
        "end of a word",
        "wide gap",
    ],
)
def test_value_behind_its_label(make_library: MakeLibrary, line: str, expected: tuple[str, str, str]) -> None:
    body = f"""
        label, wording, rest = page.split_label(*LABELS)
        assert (label.role, str(wording), str(rest)) == {expected}
        {READ_ALL}
    """
    library = make_library({"first": body}, labels=INLINE_LABELS)

    parse_as(Complete, make_pdf(draw_lines(line)), library)


def test_label_inside_a_line(make_library: MakeLibrary) -> None:
    body = f"assert page.split_label(*LABELS) is None\n{READ_ALL}"
    library = make_library({"first": body}, labels=INLINE_LABELS)

    parse_as(Complete, make_pdf(draw_lines("See Order no: 17")), library)


def test_missing_value_is_a_leftover(make_library: MakeLibrary) -> None:
    body = """
        label, wording, rest = page.split_label(*LABELS)
        document.label(wording, label)
        document.data.read("text", rest)
    """
    library = make_library({"first": body}, labels=INLINE_LABELS)

    answer = parse_as(Incomplete, make_pdf(draw_lines("Order no: 17 Phone: 23")), library)

    assert answer.data == {}
    assert [leftover.text for leftover in answer.leftovers] == ["17 Phone: 23"]
