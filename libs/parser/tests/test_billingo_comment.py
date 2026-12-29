"""Tests of the comment of billingo, which can go on on the next page, and of the slanted stamp below it."""

import pytest
from billingo import list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo import PAGE_BREAK

# So many lines that the first page is full.
LONG_COMMENT = tuple(f"This is line {number} of a long comment." for number in range(1, 13))


def test_comment_goes_on_on_the_next_page() -> None:
    first, last = LONG_COMMENT[:9], LONG_COMMENT[9:]
    lines = (*first, PAGE_BREAK, *last)
    changed = vary(comment=lines, space=30)

    assert read_fields(changed)["comment"] == "\n".join(LONG_COMMENT)


def test_comment_does_not_go_on_after_a_page_with_room() -> None:
    changed = vary(comment=("One.", PAGE_BREAK, "Two."), stamp="")

    assert list_leftovers(changed) == ["Two."]


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (38.4, 700),
        (300, 623),
        (41.4, 645),
    ],
)
def test_text_far_from_the_comment_is_a_leftover(left: float, top: float) -> None:
    changed = vary(extra=((1, left, top, "Unpaid", 9),))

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
    straight = (1, 47.6, 625, "PAID", 10.2)

    assert list_leftovers(vary(stamp="", extra=(straight,))) == ["PAID"]


@pytest.mark.parametrize("line", ["DUE DATE: 7", "x DUE DATE: 7", "PAYMENT METHOD: x", "COMMENT", "VAT: 7"])
def test_label_in_a_comment_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(comment=("Fly it.", line)))


def test_unknown_label_in_a_comment_is_a_warning() -> None:
    assert list_warnings(vary(comment=("Late fee: 7",))) == ["labelled_line_in_text"]
