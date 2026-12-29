"""Tests of labels and second products in the free texts of Invoice / Purchase Confirmed."""

from dataclasses import replace

import pytest
from purchase_confirmed import COLUMNS, PLAIN, is_left, leave_out, list_leftovers, vary


@pytest.mark.parametrize(
    "line", ["Total paid $5.00", "Date: 5", "Payment method", "Tax #: 5", "Subtotal", "Invoice # 5"]
)
@pytest.mark.parametrize("name", ["seller", "address", "buyer", "product"])
def test_known_label_in_a_free_text(name: str, line: str) -> None:
    assert is_left(line, vary(**{name: ("Maple", line, "Nowhere")}))


@pytest.mark.parametrize(
    "line",
    [
        "Sam total paid 5",
        "Sam Subtotal five",
        "Sam sales tax",
        "Sam Date 5",
        "Sam coupon: 5",
        "Sam invoice # five",
        "Hut.Invoice # 17",
        "Hut.Subtotal 17",
        "HutInvoice # 17",
    ],
)
@pytest.mark.parametrize("name", ["seller", "address", "buyer"])
def test_known_label_in_the_middle_of_a_line(name: str, line: str) -> None:
    assert is_left(line, vary(**{name: ("Maple", line)}))


@pytest.mark.parametrize("space", [0, 18, 42.75])
def test_two_products(space: float) -> None:
    other = (("Wheel",), ("$30.00",))
    first = vary(product=("Clay",), price=("$60.00",))
    leftovers = list_leftovers(replace(first, other_products=(other,), product_space=space))

    assert {"Clay", "Wheel"} <= set(leftovers)


def test_digit_in_front_of_a_known_label() -> None:
    assert "5Tax #: QQ7" in list_leftovers(vary(address=("Maple", "5Tax #: QQ7")))


@pytest.mark.parametrize("line", ["Invoice # 5", "Order: 5", "Date 5"])
@pytest.mark.parametrize("name", ["day", "number", "transaction", "payment"])
def test_label_behind_a_value(name: str, line: str) -> None:
    others = [column for column in COLUMNS if column != name]
    text = f"{getattr(PLAIN, name)[0]} {line}"
    labels = leave_out(*others).labels
    changes = dict.fromkeys(others, ()) | {name: (text,)}

    assert is_left(line, vary(labels=labels, **changes))
