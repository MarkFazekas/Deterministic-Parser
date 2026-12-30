"""Tests of the warning about two numbers that differ, and of what rounding can explain."""

from decimal import Decimal

import pytest
from deterministic_parser.schemas.sums import (
    MISTAKE,
    ROUNDING,
    Allowed,
    TaxedRow,
    check_row,
    compare,
    describe_mismatch,
)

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


def make_row(printed: str) -> TaxedRow:
    """Takes the quantity, the unit price, the rate, the net amount, the VAT, the gross amount and the discount."""
    quantity, price, rate, *others = map(Decimal, printed.split())
    return TaxedRow(quantity, price, rate, *others)


@pytest.mark.parametrize(
    "printed",
    [
        "3 7.30 20 21.90 4.38 26.28",
        "3 7.30 20 19.71 3.94 23.65 10",
        "-3 7.30 20 -21.90 -4.38 -26.28",
        # The net amount is rounded from 10.045, and the VAT comes from either of them: 2.01 or 2.009.
        "1 10.045 20 10.05 2.01 12.06",
        # 0.35 of the printed net amount is 3.5, and that of the exact one is 3.36.
        "1 9.6 35 10 3 13",
        "1 9.6 35 10 4 14",
    ],
)
def test_right_row_has_no_mismatch(printed: str) -> None:
    decimals = 2 if "." in printed.split()[3] else 0

    assert not list(check_row(make_row(printed), 1, decimals))


@pytest.mark.parametrize(
    ("printed", "message"),
    [
        (
            "3 7.30 20 21.91 4.38 26.29",
            "The unit price of item 1 times its quantity is 21.90, but its net amount is 21.91.",
        ),
        # No tolerance grows with the quantity.
        (
            "10000 0.01 0 100.01 0 100.01",
            "The unit price of item 1 times its quantity is 100.00, but its net amount is 100.01.",
        ),
        (
            "3 7.30 20 21.90 4.38 26.28 10",
            "The unit price of item 1 times its quantity, less the discount, is 19.71, but its net amount is 21.90.",
        ),
        ("3 7.30 20 21.90 4.39 26.29", "The VAT rate of item 1 gives 4.38, but its VAT is 4.39."),
        (
            "3 7.30 20 21.90 4.38 26.29",
            "The net amount and the VAT of item 1 add up to 26.28, but its gross amount is 26.29.",
        ),
    ],
)
def test_wrong_number_in_a_row_is_a_mistake(printed: str, message: str) -> None:
    found = list(check_row(make_row(printed), 1, 2))

    assert found == [(MISTAKE, message)]


@pytest.mark.parametrize(
    ("printed", "code"),
    [
        # The VAT is a unit off, then two.
        ("3 7.30 20 21.90 4.39 26.29", ROUNDING),
        ("3 7.30 20 21.90 4.40 26.30", MISTAKE),
        # Without a rate there is nothing to round.
        ("3 7.30 0 21.90 0.01 21.91", MISTAKE),
        # The gross amount is the rounded one of 1.0049 with its VAT, and then no rounded one.
        ("1 1.0049 50 1.00 0.50 1.51", ROUNDING),
        ("1 1.0049 50 1.00 0.50 1.52", MISTAKE),
    ],
)
def test_layout_allows_a_rounding(printed: str, code: str) -> None:
    allowed = Allowed(vat=2, gross=3)
    found = check_row(make_row(printed), 1, 2, allowed)

    assert [mismatch.code for mismatch in found] == [code]
