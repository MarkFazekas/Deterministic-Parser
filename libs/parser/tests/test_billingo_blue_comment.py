"""Tests of the comment in the blue design of billingo, which can go on on the next page, and of the slanted stamp."""

import pytest
from billingo_blue import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo_blue import PAGE_BREAK

LONG_COMMENT = tuple(f"This is line {number} of a long comment." for number in range(1, 13))


def test_comment_goes_on_on_the_next_page() -> None:
    first, last = LONG_COMMENT[:9], LONG_COMMENT[9:]
    changed = vary(comment=(*first, PAGE_BREAK, *last), space=79)

    assert read_fields(changed)["comment"] == "\n".join(LONG_COMMENT)
    assert not list_warnings(changed)


@pytest.mark.parametrize("space", [150, 170, 200])
def test_comment_can_start_on_the_next_page(space: float) -> None:
    """The label, the first line and the stamp of a short comment move together."""
    changed = vary(is_comment_moved=True, space=space)

    assert read_fields(changed) == read_fields(PLAIN)
    assert not list_warnings(changed)


def test_comment_has_to_start_below_the_total() -> None:
    assert "Keep the glass dry." in list_leftovers(vary(is_comment_moved=True))


def test_comment_does_not_go_on_after_a_page_with_room() -> None:
    changed = vary(comment=("One.", PAGE_BREAK, "Two."), stamp="")

    assert list_leftovers(changed) == ["Two."]


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (38.4, 700),
        (300, 546),
        (41.4, 560),
    ],
)
def test_text_far_from_the_comment_is_a_leftover(left: float, top: float) -> None:
    changed = vary(extra=((1, left, top, "Unpaid", 7.2),))

    assert "Unpaid" in " ".join(list_leftovers(changed))


@pytest.mark.parametrize("count", range(1, 6))
def test_comment_of_some_lines_is_read(count: int) -> None:
    lines = LONG_COMMENT[:count]

    fields = read_fields(vary(comment=lines))
    assert fields["comment"] == "\n".join(lines)


def test_empty_paragraph_is_no_end() -> None:
    fields = read_fields(vary(comment=("One.", "", "Two.")))

    assert fields["comment"] == "One.\nTwo."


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


@pytest.mark.parametrize("shift", [-1.1, -0.6, 0, 0.6, 1])
def test_stamp_without_a_comment_is_read(shift: float) -> None:
    """The browser moves it a little, so its distance from the label differs from one height to the next."""
    fields = read_fields(vary(comment=(), stamp_shift=shift))

    assert fields["stamp"] == "PAID"
    assert "comment" not in fields


@pytest.mark.parametrize("shift", [-2, 2])
def test_stamp_out_of_its_place_is_a_leftover(shift: float) -> None:
    assert "PAID" in list_leftovers(vary(comment=(), stamp_shift=shift))


def test_straight_word_is_no_stamp() -> None:
    straight = (1, 47.6, 597, "PAID", 10.2)

    assert list_leftovers(vary(stamp="", extra=(straight,))) == ["PAID"]


@pytest.mark.parametrize("line", ["DUE DATE: 7", "x DUE DATE: 7", "PAYMENT METHOD: x", "COMMENT", "VAT: 7", "VAT : 7"])
def test_label_in_a_comment_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(comment=("Keep it dry.", line)))


@pytest.mark.parametrize("line", ["Lamp oil: 7", "Company registration number: 7", "VAT is paid by the buyer"])
def test_usual_line_of_a_comment_is_no_warning(line: str) -> None:
    """Most originals have a line with a colon there, so a warning about it would say nothing."""
    assert read_fields(vary(comment=(line,)))["comment"] == line
    assert not list_warnings(vary(comment=(line,)))


def test_number_of_another_document_is_in_the_comment() -> None:
    line = "Made from the proforma LAN / 000005"
    fields = read_fields(vary(comment=(line,)))

    assert fields["comment"] == line
