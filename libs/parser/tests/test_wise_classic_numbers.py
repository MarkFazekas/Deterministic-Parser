"""Tests of long numbers, and of digits below a number, in the table of Invoice / Wise Classic."""

from dataclasses import replace
from decimal import Decimal

import pytest
from wise_classic import PLAIN, change_chair, list_leftovers, read_complete


def test_number_in_two_lines() -> None:
    free = ("Gift", "$0.00", "12,234,567.12\n5", "$0.00")
    changed = replace(PLAIN, items=(*PLAIN.items, free))
    items = read_complete(changed).data.model_dump()["items"]

    assert items[-1]["quantity"] == Decimal("12234567.125")


def test_full_line_that_does_not_add_up_is_a_leftover() -> None:
    item = ("Gift", "$1.00", "12,234,567.12\n5", "$0.00")
    changed = replace(PLAIN, items=(*PLAIN.items, item))
    leftovers = list_leftovers(changed)

    assert sorted(leftovers) == ["$0.00", "$1.00", "12,234,567.12", "5"]


@pytest.mark.parametrize(
    "numbers",
    [
        ("$40.00\n4", "2", "$80.00"),
        ("$40.00", "2\n0", "$80.00"),
        ("$40.00", "2", "$80.0\n0"),
        ("$0.00", "2\n0", "$0.00"),
    ],
    ids=["unit cost", "quantity", "amount", "free item"],
)
def test_number_goes_on_only_if_its_line_is_full(numbers: tuple[str, ...]) -> None:
    printed = "\n".join(("Garden chair", *numbers)).split("\n")

    assert sorted(list_leftovers(change_chair(*numbers))) == sorted(printed)


@pytest.mark.parametrize(
    ("right", "digit", "numbers"),
    [
        (422, "4", ("$92.50", "1", "$92.50")),
        (493, "0", ("$0.00", "2", "$0.00")),
    ],
    ids=["unit cost", "quantity"],
)
def test_digit_below_a_number_is_a_leftover(right: float, digit: str, numbers: tuple[str, ...]) -> None:
    # One line below the numbers of the first item.
    extra = (right - 5.56, 356.2, digit, 10)
    changed = replace(change_chair(*numbers), extra=(extra,))

    assert digit in list_leftovers(changed)


@pytest.mark.parametrize("price", ["$0.0000001", "$0.00000001"])
def test_very_small_unit_cost(price: str) -> None:
    answer = read_complete(change_chair(price, "2", "$0.00"))
    items = answer.data.model_dump()["items"]

    assert items[0]["unit_cost"] == Decimal(price.strip("$"))
