"""Tests of the warning about two numbers that differ, and of what rounding can explain."""

from decimal import Decimal

import pytest
from deterministic_parser.schemas.sums import MISTAKE, ROUNDING, compare, describe_mismatch

ITEM_SUM = ("The items add up to", Decimal("40.00"))


@pytest.mark.parametrize(
    ("printed", "decimals", "rounded", "code"),
    [
        ("40.01", 2, 0, MISTAKE),
        ("40.01", 2, 1, MISTAKE),
        ("40.01", 2, 2, ROUNDING),
        ("39.99", 2, 2, ROUNDING),
        ("40.02", 2, 3, MISTAKE),
        ("40.02", 2, 4, ROUNDING),
        ("40.10", 2, 19, MISTAKE),
        # An amount that is multiplied by a rate counts as a part of one.
        ("40.006", 2, Decimal("1.2"), ROUNDING),
        ("40.007", 2, Decimal("1.2"), MISTAKE),
        ("41", 0, 2, ROUNDING),
        ("40.002", 3, 3, MISTAKE),
    ],
)
def test_each_rounded_amount_explains_half_a_unit(
    printed: str, decimals: int, rounded: Decimal | int, code: str
) -> None:
    total = ("the total is", Decimal(printed))

    assert describe_mismatch(ITEM_SUM, total, decimals, rounded).code == code


@pytest.mark.parametrize(
    ("printed", "decimals", "message"),
    [
        ("41.5", 2, "The items add up to 40.00, but the total is 41.50."),
        ("-41.525", 2, "The items add up to 40.00, but the total is -41.525."),
        ("41", 0, "The items add up to 40, but the total is 41."),
    ],
)
def test_the_message_names_both_numbers(printed: str, decimals: int, message: str) -> None:
    total = ("the total is", Decimal(printed))

    assert describe_mismatch(ITEM_SUM, total, decimals).message == message


def test_the_same_number_is_no_mismatch() -> None:
    assert not list(compare(ITEM_SUM, ("the total is", Decimal(40)), 2))


def test_any_difference_is_a_mistake_by_default() -> None:
    found = list(compare(ITEM_SUM, ("the total is", Decimal("40.01")), 2))

    assert [mismatch.code for mismatch in found] == [MISTAKE]
