"""Tests of the parse operation: every visible character is accounted for exactly once."""

import json
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from checks import assert_unreadable, only, parse_as
from deterministic_parser import (
    Ambiguous,
    Complete,
    Incomplete,
    UnknownLayout,
    UnreadableReason,
    parse_pdf,
    serialize_result,
)
from deterministic_parser.result import SchemaVersion
from made_pdfs import draw_text, make_pdf

if TYPE_CHECKING:
    from pathlib import Path

    from conftest import MakeLibrary

READ_ALL = 'document.data.read("text", page)'
NAME_AND_TOTAL = make_pdf(draw_text(50, 100, "Name Ann") + draw_text(50, 130, "Total 9.50"))


def test_unclaimed_text_is_a_leftover_with_its_place(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", page.lines[0])'})

    answer = parse_as(Incomplete, NAME_AND_TOTAL, library)

    assert answer.schema_version == SchemaVersion(document_type="note", name="first", version="0001")
    assert answer.data == {"text": "Name Ann"}
    leftover = only(answer.leftovers)
    assert (leftover.text, leftover.page) == ("Total 9.50", 1)
    # The widths of the letters in Helvetica add up to 4447 thousandths of the font size.
    assert [leftover.box.left, leftover.box.right] == pytest.approx([50, 94.47])
    # Helvetica reaches 207 thousandths of the font size below the baseline.
    assert [leftover.box.top, leftover.box.bottom] == pytest.approx([122.07, 132.07])


def test_leftovers_of_every_page_are_listed(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.fixed_text(page, "stays")'})
    pdf = make_pdf(draw_text(50, 100, "one stays two") + draw_text(300, 100, "far"), draw_text(50, 100, "next page"))

    answer = parse_as(Incomplete, pdf, library)

    texts = [(leftover.text, leftover.page) for leftover in answer.leftovers]
    assert texts == [("one", 1), ("two", 1), ("far", 1), ("next page", 2)]


@pytest.mark.parametrize(
    "body",
    [
        'document.data.read("text", page)\ndocument.data.read("total", page.lines[1])',
        'document.data.read("text", page)\ndocument.label_by_place(page.lines[1], Label("total"))',
        'document.data.read("text", page)\ndocument.label(page.lines[1], Label("total", "Total 9.50"))',
        'document.data.read("text", page)\ndocument.fixed_text(page, "Total")',
        'document.data.read("text", page)\ndocument.variable_text("total", page.lines[1])',
        'document.data.read("text", page)\ntry: document.fixed_text(page, "Total")\nexcept SchemaError: pass',
    ],
    ids=["data", "label by place", "label", "fixed text", "variable text", "caught"],
)
def test_claiming_twice_fails(make_library: MakeLibrary, body: str) -> None:
    answer = parse_as(Incomplete, NAME_AND_TOTAL, make_library({"first": body}))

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


def test_error_keeps_what_was_read(make_library: MakeLibrary) -> None:
    body = """
        document.data.read("text", page.lines[0])
        document.data.add_row("rows").read("text", page.find("Total"))
        document.data.read("total", page.find("9.50"), convert=lambda text: Decimal(text) / 0)
    """
    library = make_library({"first": body})

    answer = parse_as(Incomplete, NAME_AND_TOTAL, library)

    assert answer.data == {"text": "Name Ann", "rows": [{"text": "Total"}]}
    assert [leftover.text for leftover in answer.leftovers] == ["9.50"]
    assert "DivisionByZero" in str(answer.failure)


def test_memory_limit_is_no_fault_of_the_schema(make_library: MakeLibrary) -> None:
    library = make_library({"first": "raise MemoryError"})

    assert_unreadable(NAME_AND_TOTAL, UnreadableReason.TOO_MUCH_MEMORY, library)


def test_leaving_the_program_only_fails_the_schema(make_library: MakeLibrary) -> None:
    library = make_library({"first": "raise SystemExit(3)", "second": READ_ALL})

    assert parse_as(Complete, NAME_AND_TOTAL, library).schema_version.name == "second"


@pytest.mark.parametrize("kind", ["float", "tuple[float | None, ...]", "Rate", "dict[str, Rate]"])
def test_model_with_a_float_is_refused(make_library: MakeLibrary, tmp_path: Path, kind: str) -> None:
    library = make_library({"first": READ_ALL})
    path = only(tuple(tmp_path.glob("*/note/first/v0001/schema.py")))
    code = path.read_text().replace(
        "class Data(Base):", f"class Rate(BaseModel):\n    rate: float\nclass Data(Base):\n    odd: {kind} = 0"
    )
    path.write_text(code)

    answer = parse_as(Incomplete, NAME_AND_TOTAL, library)

    assert "a float cannot hold" in str(answer.failure)


def test_error_does_not_stop_other_schemas(make_library: MakeLibrary) -> None:
    library = make_library({"first": "raise RuntimeError", "second": READ_ALL})

    assert parse_as(Complete, NAME_AND_TOTAL, library).schema_version.name == "second"


@pytest.mark.parametrize(
    ("body", "failure"),
    [
        (f'{READ_ALL}\ndocument.data.derive("txet", "x")', "txet: Extra inputs are not permitted"),
        (f'{READ_ALL}\ndocument.data.add_row("rows").derive("txet", "x")', "rows.0.text: Field required"),
        (f'{READ_ALL}\ndocument.data.derive("total", "a lot")', "total: Input should be a valid decimal"),
        (f'{READ_ALL}\ndocument.data.derive("text", "x")', 'The field "text" is read twice'),
        (f'{READ_ALL}\ndocument.data.derive("total", 9.5)', 'The field "total" cannot hold a float'),
        (f'{READ_ALL}\ndocument.data.add_row("text")', 'The field "text" is not a list of rows'),
        (f"{READ_ALL}\npage.within(top=500).left", "a text that has no characters"),
    ],
    ids=["unknown field", "unknown field of a row", "wrong value", "twice", "float", "not a list", "no edge"],
)
def test_mistake_of_a_schema_prevents_a_success(make_library: MakeLibrary, body: str, failure: str) -> None:
    answer = parse_as(Incomplete, NAME_AND_TOTAL, make_library({"first": body}))

    assert failure in str(answer.failure)
    assert answer.leftovers == ()


def test_model_inherits_from_its_document_type(make_library: MakeLibrary) -> None:
    library = make_library({"first": READ_ALL}, parent="BaseModel")

    assert "inherits from Base" in str(parse_as(Incomplete, NAME_AND_TOTAL, library).failure)


@pytest.mark.parametrize("option", ["check", "type_check"])
def test_broken_check_is_reported(make_library: MakeLibrary, option: str) -> None:
    library = make_library({"first": READ_ALL}, **{option: "1 / 0"})

    answer = parse_as(Incomplete, NAME_AND_TOTAL, library)

    assert "ZeroDivisionError" in str(answer.failure)
    assert answer.data == {}


def test_schema_is_loaded_only_when_its_check_matches(make_library: MakeLibrary, tmp_path: Path) -> None:
    library = make_library({"first": READ_ALL}, check="False")
    only(tuple(tmp_path.glob("*/note/first/v0001/schema.py"))).write_text("raise RuntimeError")

    assert parse_pdf(NAME_AND_TOTAL, library) == UnknownLayout()


@pytest.mark.parametrize("option", ["check", "type_check"])
def test_schema_reads_only_what_its_checks_accept(make_library: MakeLibrary, option: str) -> None:
    library = make_library({"first": READ_ALL}, **{option: 'first_page.find("Name") is not None'})

    parse_as(Complete, NAME_AND_TOTAL, library)
    assert parse_pdf(make_pdf(draw_text(50, 100, "Names")), library) == UnknownLayout()


def test_checks_see_the_first_page_with_text(make_library: MakeLibrary) -> None:
    library = make_library({"first": 'document.data.read("text", *document.pages)'}, check='str(first_page) == "Hello"')

    parse_as(Complete, make_pdf(b"", draw_text(50, 100, "Hello"), draw_text(50, 100, "World")), library)


def test_document_of_several_types_is_offered_to_all(make_library: MakeLibrary) -> None:
    library = make_library({"letter/first": READ_ALL, "notice/second": READ_ALL})

    answer = parse_as(Ambiguous, NAME_AND_TOTAL, library)

    assert [match.schema_version.document_type for match in answer.matches] == ["letter", "notice"]


def test_folder_of_a_version_has_a_strict_name(make_library: MakeLibrary, tmp_path: Path) -> None:
    library = make_library({"first": READ_ALL})
    folder = next(tmp_path.glob("*/note/first/v0001"))
    folder.rename(folder.with_name("v1"))

    assert "such as v0001" in str(parse_as(Incomplete, NAME_AND_TOTAL, library).failure)


def test_amounts_keep_their_digits(make_library: MakeLibrary) -> None:
    body = (
        'document.data.read("total", page.find("9.50"), convert=Decimal)\ndocument.fixed_text(page, "Name Ann Total")'
    )

    answer = parse_as(Complete, NAME_AND_TOTAL, make_library({"first": body}))

    assert answer.data.model_dump()["total"] == Decimal("9.50")
    assert '"total": "9.50"' in serialize_result(answer)
