"""Tests of the comment and the stamp, which all designs of billingo share."""

from typing import TYPE_CHECKING

import pytest
from billingo_all import EACH_DESIGN

if TYPE_CHECKING:
    from billingo_all import Design

pytestmark = EACH_DESIGN


@pytest.mark.parametrize("line", ["Late fee: 7", "Kite licence and company registration number: 7"])
def test_text_of_the_seller_is_no_warning(design: Design, line: str) -> None:
    """The label is not one of the schema, or its words are the end of another one."""
    changed = design.vary(comment=(line,))

    assert design.read_fields(changed)["comment"] == line
    assert not design.list_warnings(changed)


def test_label_with_a_number_is_a_warning(design: Design) -> None:
    line = "Buyer number 7"
    changed = design.vary(comment=(line,))

    assert design.read_fields(changed)["comment"] == line
    assert design.list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("line", ["Thanks TOTAL DUE: 500 Ft", "Our IBAN: EX33 3000", "x VAT ID: 7", "x total due : 7"])
def test_label_inside_a_line_is_a_warning(design: Design, line: str) -> None:
    changed = design.vary(comment=("Fly it.", line))

    assert design.read_fields(changed)["comment"] == f"Fly it.\n{line}"
    assert design.list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize(
    "line", ["Our IBAN 7", "Thanks TOTAL DUE: soon", "7 IBAN: x", "Subtotal due: 7", "Ask the seller 7"]
)
def test_word_of_a_label_inside_a_line_is_no_label(design: Design, line: str) -> None:
    assert not design.list_warnings(design.vary(comment=(line,)))


@pytest.mark.parametrize(
    "line", ["Please keep to the due date.", "Due date by agreement", "The payment method is up to you"]
)
def test_words_of_a_label_in_a_sentence_are_a_warning(design: Design, line: str) -> None:
    changed = design.vary(comment=("Fly it.", line))

    assert design.read_fields(changed)["comment"] == f"Fly it.\n{line}"
    assert design.list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize("line", ["Buyers like it.", "Seller & Sons", "Seller, Kim", "VAT is owed by the buyer"])
def test_word_of_a_label_in_a_sentence_is_no_label(design: Design, line: str) -> None:
    assert not design.list_warnings(design.vary(comment=(line,)))


@pytest.mark.parametrize(
    "line",
    [
        "DUE DATE: 7",
        "x DUE DATE: 7",
        "PAYMENT METHOD: x",
        "COMMENT",
        "VAT: 7",
        "VAT : 7",
        "Buyer: Kim",
        "- Total due 7",
    ],
)
def test_label_in_a_comment_is_a_leftover(design: Design, line: str) -> None:
    assert line in design.list_leftovers(design.vary(comment=("Fly it.", line)))


def test_empty_paragraph_is_no_end_of_a_comment(design: Design) -> None:
    changed = design.vary(comment=("One.", "", "Two."))

    assert design.read_fields(changed)["comment"] == "One.\nTwo."


@pytest.mark.parametrize("stamp", ["CANCELLED", "UNPAID", "VOID", "Paid"])
def test_unknown_stamp_is_returned_with_a_warning(design: Design, stamp: str) -> None:
    changed = design.vary(stamp=stamp)
    warning = design.read_complete(changed).warnings[0]

    assert design.read_fields(changed)["stamp"] == stamp
    assert design.list_warnings(changed) == ["unknown_message"]
    assert stamp in warning.message


@pytest.mark.parametrize("stamp", ["7", "PAID 7", "DUE: 7"])
def test_other_stamp_is_a_leftover(design: Design, stamp: str) -> None:
    assert design.list_leftovers(design.vary(stamp=stamp)) == [stamp]
