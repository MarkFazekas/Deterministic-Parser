"""Tests of the parse operation: how a schema separates a label from the value behind it."""

from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import Complete, Incomplete
from made_pdfs import draw_lines, draw_text, make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary
    from deterministic_parser import SchemaLibrary

LABELS = """
    Label("kite", "Kite"), Label("kite code", "Kite code:"), Label("phone", "Phone:", "Tel."), Label("tax", "Tax ID"),
"""
READ = """
    found = document.split_label(page, *LABELS)
    document.label(found.wording, found.label)
    document.data.read("text", found.rest)
"""


def list_leftovers(pdf: bytes, library: SchemaLibrary) -> list[str]:
    """Returns the leftovers of a schema that could read nothing but the label."""
    answer = parse_as(Incomplete, pdf, library)

    assert answer.failure is None
    assert answer.data == {}
    return [leftover.text for leftover in answer.leftovers]


@pytest.mark.parametrize(
    ("line", "name", "expected"),
    [
        ("Kite code: 17", "kite code", "17"),
        ("Kite 17", "kite", "17"),
        ("Tel. 23", "phone", "23"),
        ("Kite code:", "kite code", None),
        ("Kite code: 17 my phone 23", "kite code", "17 my phone 23"),
        ("Kite code: open 10:30", "kite code", "open 10:30"),
        ("Kite code: 10: 30", "kite code", "10: 30"),
        ("Kite code: https://shop.example", "kite code", "https://shop.example"),
        ("Kite code: c/o: Sam", "kite code", "c/o: Sam"),
    ],
)
def test_value_behind_its_label(make_library: MakeLibrary, line: str, name: str, expected: str | None) -> None:
    body = f"{READ}\n    assert found.label.role == {name!r}"
    library = make_library({"first": body}, labels=LABELS)
    pdf = make_pdf(draw_lines(line))
    assert parse_as(Complete, pdf, library).data.model_dump()["text"] == expected


@pytest.mark.parametrize(
    ("line", "leftover"),
    [
        ("Kite code: 17 Phone: 23", "17 Phone: 23"),
        ("Kite code: 17 PHONE: 23", "17 PHONE: 23"),
        ("Kite code: 17 tel. 23", "17 tel. 23"),
        ("Kite code: Phone:", "Phone:"),
        ("Kite code: 17 Fax: 23", "17 Fax: 23"),
        ("Kite code: 17 Microphone: 23", "17 Microphone: 23"),
        ("Kite code: 17 Fax.: 23", "17 Fax.: 23"),
        ("Kite code: 17 Fax : 23", "17 Fax : 23"),
        ("Tax ID: 17", ": 17"),
        ("Tax ID:17", ":17"),
    ],
)
def test_unclear_value_is_a_leftover(make_library: MakeLibrary, line: str, leftover: str) -> None:
    library = make_library({"first": READ}, labels=LABELS)

    assert list_leftovers(make_pdf(draw_lines(line)), library) == [leftover]


def test_text_far_behind_a_label_is_not_its_value(make_library: MakeLibrary) -> None:
    drawing = draw_text(50, 100, "Kite code:") + draw_text(300, 100, "PAID")
    library = make_library({"first": READ}, labels=LABELS)

    assert list_leftovers(make_pdf(drawing), library) == ["PAID"]


def test_label_that_was_not_asked_for_ends_the_value(make_library: MakeLibrary) -> None:
    body = READ.replace("*LABELS", "LABELS[1]")
    library = make_library({"first": body}, labels=LABELS)
    pdf = make_pdf(draw_lines("Kite code: 17 Phone: 23"))

    assert list_leftovers(pdf, library) == ["17 Phone: 23"]


@pytest.mark.parametrize("line", ["See Kite code: 17", "Kite code: 17", "KITE 17", "KITE CODE: 17", "17"])
def test_line_does_not_start_with_the_label(make_library: MakeLibrary, line: str) -> None:
    body = """
        assert document.split_label(page, LABELS[0]) is None
        document.data.read("text", page)
    """
    library = make_library({"first": body}, labels=LABELS)

    parse_as(Complete, make_pdf(draw_lines(line)), library)


def test_label_must_be_declared(make_library: MakeLibrary) -> None:
    body = 'document.split_label(page, Label("fax", "Fax:"))'
    library = make_library({"first": body}, labels=LABELS)

    answer = parse_as(Incomplete, make_pdf(draw_lines("Fax: 17")), library)

    assert "is missing in the labels" in str(answer.failure)
