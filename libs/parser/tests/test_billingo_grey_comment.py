"""Tests of the comment of the older design of billingo, and of the slanted stamp below it."""

import pytest
from billingo_grey import list_leftovers, vary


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


def test_straight_word_is_no_stamp() -> None:
    straight = (1, 47.6, 565, "PAID", 10.2)

    assert list_leftovers(vary(stamp="", extra=(straight,))) == ["PAID"]


def test_registration_number_is_a_leftover() -> None:
    line = "COMPANY REGISTRATION NUMBER: 7"
    assert line in list_leftovers(vary(comment=(line,)))
