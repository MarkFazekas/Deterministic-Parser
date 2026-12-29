"""Tests of the comment of the older design of billingo, and of the slanted stamp below it."""

import pytest
from billingo_grey import list_leftovers, list_warnings, read_complete, read_fields, vary


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (38.4, 700),
        (300, 540),
        (38.4, 570),
    ],
)
def test_text_far_from_the_comment_is_a_leftover(left: float, top: float) -> None:
    changed = vary(extra=((1, left, top, "Unpaid", 7.2),))

    assert "Unpaid" in " ".join(list_leftovers(changed))


def test_empty_paragraph_is_no_end() -> None:
    changed = vary(comment=("One.", "", "Two."))

    assert read_fields(changed)["comment"] == "One.\nTwo."


@pytest.mark.parametrize("stamp", ["CANCELLED", "UNPAID", "VOID", "Paid"])
def test_unknown_stamp_is_returned_with_a_warning(stamp: str) -> None:
    changed = vary(stamp=stamp)
    warning = read_complete(changed).warnings[0]

    assert read_fields(changed)["stamp"] == stamp
    assert list_warnings(changed) == ["unknown_message"]
    assert stamp in warning.message


@pytest.mark.parametrize("stamp", ["7", "PAID 7", "DUE: 7"])
def test_other_stamp_is_a_leftover(stamp: str) -> None:
    assert list_leftovers(vary(stamp=stamp)) == [stamp]


def test_straight_word_is_no_stamp() -> None:
    straight = (1, 47.6, 565, "PAID", 10.2)

    assert list_leftovers(vary(stamp="", extra=(straight,))) == ["PAID"]


@pytest.mark.parametrize("line", ["DUE DATE: 7", "x DUE DATE: 7", "PAYMENT METHOD: x", "COMMENT", "VAT: 7"])
def test_label_in_a_comment_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(comment=("Fly it.", line)))


def test_unknown_label_in_a_comment_is_a_warning() -> None:
    assert list_warnings(vary(comment=("Late fee: 7",))) == ["labelled_line_in_text"]


def test_other_registration_in_a_comment_is_a_warning() -> None:
    line = "Kite licence and company registration number: 7"
    changed = vary(comment=(line,))

    assert read_fields(changed)["comment"] == line
    assert list_warnings(changed) == ["labelled_line_in_text"]
