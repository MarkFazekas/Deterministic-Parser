"""Tests of the parse operation: every visible character is accounted for exactly once."""

import json
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as
from deterministic_parser import (
    Ambiguous,
    Complete,
    Incomplete,
    serialize_result,
)
from deterministic_parser.result import SchemaVersion
from made_pdfs import draw_lines, make_pdf

if TYPE_CHECKING:
    from conftest import MakeLibrary

TOTAL_LABEL = 'Label("total", "Total 9.50"),'
READ_ALL = 'document.data.read("text", page)'
NAME_AND_TOTAL = make_pdf(draw_lines("Name Ann", "Total 9.50"))


def test_unclaimed_text_is_a_leftover_with_its_place(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", page.lines[0])'})

    answer = parse_as(Incomplete, NAME_AND_TOTAL, library)

    assert answer.schema_version == SchemaVersion(document_type="note", name="first", version="0001")
    assert answer.data == {"text": "Name Ann"}
    leftover = only(answer.leftovers)
    assert (leftover.text, leftover.page) == ("Total 9.50", 1)
    # The widths of the letters in Helvetica add up to 4447 thousandths of the font size, and they reach 207 below
    # the baseline.
    place = {"left": 50, "top": 107.07, "right": 94.47, "bottom": 117.07}
    assert leftover.box.model_dump() == pytest.approx(place)


def test_leftovers_of_every_page_are_listed(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.fixed_text(page, "stays")'})
    first_page = draw_lines("one stays two") + draw_lines("far", left=300)
    pdf = make_pdf(first_page, draw_lines("next page"))

    answer = parse_as(Incomplete, pdf, library)

    assert [leftover.text for leftover in answer.leftovers] == ["one", "two", "far", "next page"]
    assert [leftover.page for leftover in answer.leftovers] == [1, 1, 1, 2]


@pytest.mark.parametrize(
    "body",
    [
        'document.data.read("text", page)\ndocument.data.read("total", page.lines[1])',
        'document.data.read("text", page)\ndocument.label_by_place(page.lines[1], LABELS[0])',
        'document.data.read("text", page)\ndocument.label(page.lines[1], LABELS[0])',
        'document.data.read("text", page)\ndocument.fixed_text(page, "Total")',
        'document.data.read("text", page)\ndocument.variable_text("total", page.lines[1])',
        'document.data.read("text", page)\ntry: document.fixed_text(page, "Total")\nexcept SchemaError: pass',
    ],
    ids=["data", "label by place", "label", "fixed text", "variable text", "caught"],
)
def test_claiming_twice_fails(make_library: MakeLibrary, body: str) -> None:
    answer = parse_as(Incomplete, NAME_AND_TOTAL, make_library({"first": body}, labels=TOTAL_LABEL))

    assert "claimed already" in str(answer.failure)
    assert answer.data == {"text": "Name Ann\nTotal 9.50"}


def test_claiming_twice_in_one_call_fails(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", page, page.lines[0])'})

    answer = parse_as(Incomplete, NAME_AND_TOTAL, library)

    assert "claimed already" in str(answer.failure)
    assert [leftover.text for leftover in answer.leftovers] == ["Name Ann", "Total 9.50"]


def test_several_complete_parses_are_ambiguous(make_library: MakeLibrary) -> None:
    library = make_library(
        {
            "second": 'document.variable_text("all", page)\ndocument.warn("odd", "Look at it.")',
            "first": READ_ALL,
            "third": "",
        }
    )

    answer = parse_as(Ambiguous, NAME_AND_TOTAL, library)
    matches = json.loads(serialize_result(answer))["matches"]

    assert [match["schema_version"]["name"] for match in matches] == ["first", "second"]
    assert matches[0]["data"]["text"] == "Name Ann\nTotal 9.50"
    assert matches[1]["variable_texts"] == [{"name": "all", "text": "Name Ann\nTotal 9.50"}]
    assert matches[1]["warnings"][0]["code"] == "odd"


def test_best_match_has_the_fewest_leftovers(make_library: MakeLibrary) -> None:
    library = make_library(
        {"a_poor": 'document.fixed_text(page, "Name")', "b_better": 'document.data.read("text", page.lines[1])'}
    )

    assert parse_as(Incomplete, NAME_AND_TOTAL, library).schema_version.name == "b-better"


def test_tie_is_decided_by_name(make_library: MakeLibrary) -> None:
    library = make_library({"a_type/second": "", "b_type/first": ""})

    assert parse_as(Incomplete, NAME_AND_TOTAL, library).schema_version.name == "first"


def test_amounts_keep_their_digits(make_library: MakeLibrary) -> None:
    body = 'document.data.read("total", page.find_words("9.50"), convert=Decimal)\ndocument.fixed_text(page, "Name Ann Total")'

    answer = parse_as(Complete, NAME_AND_TOTAL, make_library({"first": body}))

    assert answer.data.model_dump()["total"] == Decimal("9.50")
    assert '"total": "9.50"' in serialize_result(answer)
