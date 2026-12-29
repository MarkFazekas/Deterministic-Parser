"""Tests of the comment of billingo, which can go on on the next page, and of the slanted stamp below it."""

import pytest
from billingo import list_leftovers, read_fields, vary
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


def test_straight_word_is_no_stamp() -> None:
    straight = (1, 47.6, 625, "PAID", 10.2)

    assert list_leftovers(vary(stamp="", extra=(straight,))) == ["PAID"]
