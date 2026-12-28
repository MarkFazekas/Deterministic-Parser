"""Tests of what is not certain in the receipts of Invoice / Purchase Confirmed, so that it stays a leftover."""

from typing import TYPE_CHECKING

import pytest
from purchase_confirmed import COLUMNS, PLAIN, is_left, leave_out, list_leftovers, vary

if TYPE_CHECKING:
    from made_purchases import MadePurchase, MadeRow

SUBTOTAL, COUPON, TAX = PLAIN.rows
LABELS = PLAIN.labels
SELLER, EMAIL = PLAIN.seller


def with_coupon(*label: str, amount: str = "-$18.00") -> MadePurchase:
    return vary(rows=(SUBTOTAL, (label, (amount,)), TAX))


@pytest.mark.parametrize("name", [*COLUMNS[1:], "price", "paid"])
def test_digit_below_a_text(name: str) -> None:
    lines = (*getattr(PLAIN, name), "5")

    assert "5" in list_leftovers(vary(**{name: lines}))


def test_digit_below_the_total() -> None:
    total = (("Total paid",), ("$79.20", "5"))

    assert "5" in list_leftovers(vary(total=total))


@pytest.mark.parametrize("index", [0, 1, 2])
def test_digit_below_an_amount_of_the_totals(index: int) -> None:
    rows = list(PLAIN.rows)
    label, amount = rows[index]
    rows[index] = (label, (*amount, "5"))

    assert is_left("5", vary(rows=tuple(rows)))


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("wording", ["Due date", "Order no.", "Date"])
def test_other_label_of_a_column(index: int, wording: str) -> None:
    if LABELS[index] == wording:
        return
    labels = list(LABELS)
    labels[index] = wording

    assert wording in list_leftovers(vary(labels=tuple(labels)))


def test_columns_with_other_labels_only() -> None:
    labels = ("Ship to", "Due date", "Order no.", "Quote no.", "Sent with")

    assert set(labels) <= set(list_leftovers(vary(labels=labels)))


@pytest.mark.parametrize("name", COLUMNS)
def test_text_without_a_label(name: str) -> None:
    labels = leave_out(name).labels
    lines = getattr(PLAIN, name)

    assert list_leftovers(vary(labels=labels)) == list(lines)


@pytest.mark.parametrize("name", COLUMNS)
def test_label_without_a_text(name: str) -> None:
    label = LABELS[COLUMNS.index(name)]

    assert list_leftovers(vary(**{name: ()})) == [label]


@pytest.mark.parametrize("day", ["5/3/2031", "Feb 30, 2031", "3 May 2031", "May 3, 31", "Foo 3, 2031"])
def test_date_that_is_not_certain(day: str) -> None:
    assert list_leftovers(vary(day=(day,))) == ["Date", day]


@pytest.mark.parametrize(
    "number",
    ["No$ 79.20", "$-79.20", "-$79.20", "$79.2", "$79.200", "$.20", "$0079.20", "$1234.20", "79.20"],
)
def test_paid_number_that_is_not_certain(number: str) -> None:
    paid = f"{number} USD"

    assert paid in list_leftovers(vary(paid=(paid,)))


@pytest.mark.parametrize("paid", ["$79.20", "$79.20 EUR", "ABC 79.20", "KWD 79.20"])
def test_paid_currency_that_is_not_certain(paid: str) -> None:
    assert paid in list_leftovers(vary(paid=(paid,)))


@pytest.mark.parametrize("amount", ["$79", "CA$79.20", "USD 79.20", "$-79.20", "-$79.20", "79.20"])
def test_total_that_is_not_certain(amount: str) -> None:
    total = (("Total paid",), (amount,))

    assert list_leftovers(vary(total=total)) == [amount]


@pytest.mark.parametrize(
    "rows",
    [
        (SUBTOTAL, COUPON, (("Handling",), ("$5.00",)), TAX),
        (SUBTOTAL, COUPON, TAX, (("Deposit",), ("$5.00",))),
        (SUBTOTAL, COUPON, (("Late fee (10%)",), ("$7.20",))),
        (SUBTOTAL, COUPON, TAX, TAX),
        (SUBTOTAL, TAX, COUPON),
        (SUBTOTAL, COUPON, (("Sales tax",), ("$7.20",))),
        (SUBTOTAL, COUPON, (("Sales tax (10)",), ("$7.20",))),
        (SUBTOTAL, COUPON, (("Sales tax (10%)", "included"), ("$7.20",))),
        (SUBTOTAL, COUPON, (("Sales tax (10%)",), ("-$7.20",))),
        ((("Subtotal", "of all"), ("$90.00",)), COUPON, TAX),
        ((("Subtotal",), ("-$90.00",)), COUPON, TAX),
        ((("Subtotal due",), ("$90.00",)), COUPON, TAX),
    ],
)
def test_rows_that_are_not_certain(rows: tuple[MadeRow, ...]) -> None:
    assert list_leftovers(vary(rows=rows))


@pytest.mark.parametrize(
    "changed",
    [
        with_coupon("Coupon: A"),
        with_coupon("(20% off once)"),
        with_coupon("Coupon: A", "(20% on once)"),
        with_coupon("Coupon: A", "(120% off once)"),
        with_coupon("Coupon: A", "(20 off once)"),
        with_coupon("Coupon: A", "($18.00 CAD off once)"),
        with_coupon("Coupon: A", "($18.00 off once)"),
        with_coupon("Coupon: A", "(20% off once) 5"),
        with_coupon("Coupon: A", "(20% off once)", "(20% off once)"),
        with_coupon("Coupon: A", "5", "(20% off once)"),
        with_coupon("Coupon:", "A", "(20% off once)"),
        with_coupon("Coupon:", "(20% off once)"),
        with_coupon("Coupon A", "(20% off once)"),
        with_coupon("Coupon: A Fax: 5", "(20% off once)"),
        with_coupon("Coupon: A", "(20% off Date 5)"),
        with_coupon("Gift: A", "(20% off once)"),
        with_coupon("Coupon: A Paid", "(20% off once)"),
        with_coupon("Coupon: A", "(20% off once 5)"),
        with_coupon("Coupon: A", "(20% off 3 months)"),
        with_coupon("Coupon: A", "(20% off once", "5)"),
        with_coupon("Coupon: A", "(20% off once)", amount="$18.00"),
    ],
)
def test_coupon_that_is_not_certain(changed: MadePurchase) -> None:
    assert is_left("$18.00", changed)


@pytest.mark.parametrize(
    "changed",
    [
        vary(seller=(SELLER, "a      gap")),
        vary(buyer=("Sam", "a      gap")),
        vary(product=("Clay", "a      gap")),
        vary(address=("Maple", "Tax #: 5", "6")),
        vary(address=("Maple", "Tax #:")),
        vary(address=("Tax #: 5", "Tax #: 6")),
        vary(payment=("Cash",), payment_move=8),
        vary(payment=("0042",), payment_move=24),
        vary(payment=("- 0042", "- 0043"), payment_move=24),
        vary(payment=("Paid - 0042",)),
        vary(payment=("Paid- 0042",)),
        vary(payment=("PayPal 5",)),
        vary(payment=("PayPal - 123",)),
        vary(payment=("PayPal -12345",)),
        vary(payment=("Refunded",)),
        vary(payment=("PayPal paid",)),
        vary(number=("Paid",)),
        vary(transaction=("Paid",)),
        vary(address=("Maple", "Tax #: Paid")),
        vary(address=("Maple", "Tax #: QQ000077 Paid")),
        vary(address=("Maple", "Tax #: QQ000077", "PAID0000000000000000")),
        vary(number=("T 501",)),
        vary(price=("-$90.00",)),
        vary(price=("$90.00", "$90.00")),
        vary(price=()),
        vary(distances=(13.5, 15)),
        vary(distances=(30, 12)),
        vary(amount_label="Amount paid 5"),
        vary(title="Your purchase is confirmed 5"),
        vary(late_extra=((293.25, 790, "Thank you", 12),)),
    ],
)
def test_what_is_not_certain_is_a_leftover(changed: MadePurchase) -> None:
    assert list_leftovers(changed)


@pytest.mark.parametrize("left", [71.25, 116.25, 139.3, 293.25, 450])
@pytest.mark.parametrize("baseline", [118, 214, 285, 340, 440])
def test_text_between_two_parts(left: float, baseline: float) -> None:
    stray = (left, baseline, "Paid", 10.5)

    assert list_leftovers(vary(extra=(stray,)))
