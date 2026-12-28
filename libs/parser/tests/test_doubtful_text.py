"""Tests of the parse operation: what a schema cannot claim, because it is not certain."""

from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_lines, draw_text, make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary

DUE = make_pdf(draw_lines("Pay until", "2026-01-02"))
DUE_LABEL = 'Label("due date", "Due date", "Payable by"),'
READ_ALL = 'document.data.read("text", page)'
READ_COLUMNS = """
document.data.read("text", page.take_column(right=120))
for line in page.take_column(left=120).lines:
    document.data.add_row("rows").read("text", line)
"""


@pytest.mark.parametrize("printed", ["Issued on", "ISSUED ON:"])
def test_label_of_another_field_is_a_leftover(make_library: MakeLibrary, printed: str) -> None:
    body = """
        assert not document.label_by_place(page.lines[0], LABELS[0])
        document.data.read("text", page.lines[1])
    """
    library = make_library({"first": body}, labels=f'{DUE_LABEL} Label("issue date", "Issued on")')

    answer = parse_as(Incomplete, make_pdf(draw_lines(printed, "2026-01-02")), library)

    assert only(answer.leftovers).text == printed
    assert answer.warnings == ()


def test_two_labels_can_share_a_wording(make_library: MakeLibrary) -> None:
    body = """
        assert document.label_by_place(page.lines[0], LABELS[0])
        assert document.label_by_place(page.lines[1], LABELS[1])
    """
    library = make_library({"first": body}, labels=f'{DUE_LABEL} Label("payment date", "Payable by")')
    pdf = make_pdf(draw_lines("Payable by", "Payable by"))

    assert parse_as(Complete, pdf, library).warnings == ()


@pytest.mark.parametrize("claim", ["label", "label_by_place"])
def test_undeclared_label_is_an_error(make_library: MakeLibrary, claim: str) -> None:
    body = f'document.{claim}(page.lines[0], Label("due date", "Pay until"))'
    library = make_library({"first": body})

    answer = parse_as(Incomplete, DUE, library)

    assert answer.failure == 'SchemaError: The label "due date" is missing in the labels of the schema'


@pytest.mark.parametrize("convert", ["Decimal", "date.fromisoformat", "lambda text: None"])
def test_text_that_cannot_be_converted_is_a_leftover(make_library: MakeLibrary, convert: str) -> None:
    body = f"""
        assert document.data.read("total", page.lines[0], convert={convert}) is None
        document.data.read("text", page.lines[1])
    """
    library = make_library({"first": body})

    answer = parse_as(Incomplete, DUE, library)

    assert answer.failure is None
    assert answer.data == {"text": "2026-01-02"}
    assert only(answer.leftovers).text == "Pay until"


@pytest.mark.parametrize("baseline", [100, 102, 104])
def test_texts_over_each_other_are_leftovers(make_library: MakeLibrary, baseline: float) -> None:
    first = draw_text(50, 100, "TermsOfPayment")
    second = draw_text(50, baseline, "BankAccount000")
    others = draw_lines("Beside", "Next line", left=300)
    pdf = make_pdf(first + second + others)
    library = make_library({"first": READ_ALL})

    answer = parse_as(Incomplete, pdf, library)

    assert answer.data == {"text": "Beside\nNext line"}
    mixed = only(answer.leftovers).text
    assert sorted(mixed) == sorted("TermsOfPaymentBankAccount000")


def test_letter_inside_a_wider_one_is_a_leftover(make_library: MakeLibrary) -> None:
    wide = draw_text(50, 100, "WM")
    pdf = make_pdf(wide + draw_text(53, 100, "i"))
    library = make_library({"first": READ_ALL})

    assert parse_as(Incomplete, pdf, library).data == {}


@pytest.mark.parametrize(
    "drawing",
    [
        # The distances are in thousandths of the font size, and a positive one moves the next letter back.
        b"BT /F1 10 Tf 50 700 Td [(T) 160 (o) 0 (V) 80 (A) 129 (.)] TJ ET",
        b"BT /F1 10 Tf 1 0 0.3 1 50 700 Tm (Slanted) Tj ET",
        b"BT /F1 10 Tf -0.8 Tc 50 700 Td (Tight letters) Tj ET",
        b"BT /F1 10 Tf 50 700 Td (m) Tj /F1 6 Tf 4 Ts (2) Tj ET",
    ],
    ids=["pairs of letters", "slanted", "tight", "raised"],
)
def test_letters_that_only_touch_are_read(make_library: MakeLibrary, drawing: bytes) -> None:
    parse_as(Complete, make_pdf(drawing), make_library({"first": READ_ALL}))


def test_text_that_crosses_an_edge_is_in_no_column(make_library: MakeLibrary) -> None:
    crossing = draw_text(50, 100, "A text that is far too long")
    columns = draw_text(50, 115, "Left") + draw_text(120, 115, "Right")
    library = make_library({"first": READ_COLUMNS})

    answer = parse_as(Incomplete, make_pdf(crossing + columns), library)

    assert answer.data == {"text": "Left", "rows": [{"text": "Right"}]}
    assert only(answer.leftovers).text == "A text that is far too long"


def test_lines_of_a_column_with_two_texts_are_left_out(make_library: MakeLibrary) -> None:
    body = """
        document.data.read("text", *page.take_column_lines(right=300))
    """

    stamp = draw_text(200, 115, "Stamp")
    other = draw_text(400, 100, "Other")
    pdf = make_pdf(draw_lines("Name", "Street", "City") + stamp + other)
    answer = parse_as(Incomplete, pdf, make_library({"first": body}))

    assert answer.data["text"] == "Name\nCity"
    assert [leftover.text for leftover in answer.leftovers] == ["Other", "Street", "Stamp"]
