"""Tests of the title, the kind and the number of the documents of alza."""

from dataclasses import replace

import pytest
from alza import (
    CREDIT,
    PLAIN,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
)


@pytest.mark.parametrize(
    "title",
    [
        "Proforma",
        "CREDIT NOTE",
        "Invoice cancelled",
        "Refund",
    ],
)
def test_unknown_title_is_returned_without_a_kind(title: str) -> None:
    answer = read_complete(vary(words={"title": title}))

    assert answer.data.model_dump()["title"] == title
    assert answer.data.model_dump()["kind"] is None
    assert [warning.code for warning in answer.warnings] == ["unknown_kind"]


def test_kind_that_contradicts_causes_warnings() -> None:
    # The sign of the total, and the original invoice that is missing.
    warnings = list_warnings(vary(words={"title": "Credit note"}))

    assert warnings == ["contradictory_kind", "contradictory_kind"]
    invoice = {**CREDIT.words, "title": "Invoice"}
    assert list_warnings(vary(words=invoice, details=CREDIT.details)) == ["contradictory_kind"]


@pytest.mark.parametrize(
    "kind",
    [
        "Credit note",
        "Invoice 5",
        " ",
    ],
)
def test_title_and_row_of_the_kind_must_agree(kind: str) -> None:
    assert "Invoice - KTE-2032-58" in list_leftovers(vary(kind=kind))


@pytest.mark.parametrize(
    "number",
    [
        "KTE-2032-58",
        "KTE20320058",
        "KTE 27/0420",
        "58",
    ],
)
def test_number_can_have_several_forms(number: str) -> None:
    assert read_fields(vary(number=f" - {number}"))["invoice_number"] == number


@pytest.mark.parametrize(
    "number",
    [
        "Paid",
        "2032.10.06",
        "KTE-2032-58 Paid",
        "KTE-2032-58 88",
        "KTE-2032-58, 7",
    ],
)
def test_other_text_behind_the_title_is_left_over(number: str) -> None:
    leftovers = list_leftovers(vary(number=f" - {number}"))

    assert leftovers == [f"- {number}"]


def test_title_can_lack_the_number() -> None:
    fields = read_fields(vary(number=""))

    assert "invoice_number" not in fields
    assert fields["title"] == read_fields(PLAIN)["title"]


def test_unknown_sentence_below_the_title_is_left_over() -> None:
    assert list_leftovers(vary(words={"subtitle": "This is no invoice"})) == ["This is no invoice"]


def test_missing_details_say_nothing_about_the_kind() -> None:
    stray = (1, 110, 189.4, "Paid")

    answer = read_incomplete(replace(CREDIT, extra=(stray,)))

    assert "contradictory_kind" not in {warning.code for warning in answer.warnings}
