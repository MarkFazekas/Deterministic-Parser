"""Tests of what Invoice / Wise Web says about sums, also if an amount is not read."""

from dataclasses import replace

import pytest
from checks import list_sum_warnings
from wise_web import PLAIN, read_complete, read_incomplete


@pytest.mark.parametrize("place", range(5))
def test_an_unclear_amount_is_no_zero(place: int) -> None:
    rows = list(PLAIN.rows)
    label, amount = rows[place]
    rows[place] = (label, f"{amount} CHF")

    assert not list_sum_warnings(read_incomplete(replace(PLAIN, rows=tuple(rows))))


def test_products_are_checked_without_the_sums() -> None:
    items = (("Chair", "40", "2", "92.5"), ("Cushion", "12.5", "1", "five"))
    invoice = replace(PLAIN, items=items)

    assert list_sum_warnings(read_incomplete(invoice)) == [
        "The unit cost of item 1 times its quantity is 80.00, but its amount is 92.50."
    ]


def test_a_discount_above_the_subtotal() -> None:
    items = (("Chair", "99.5", "1", "99.5"), ("Voucher", "-19.9", "1", "-19.9"))
    messages = list_sum_warnings(read_complete(replace(PLAIN, items=items)))

    assert messages[0] == "The rows above the subtotal add up to 79.60, but the subtotal is 92.50."
