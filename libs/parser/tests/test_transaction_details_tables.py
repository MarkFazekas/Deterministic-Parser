"""Tests of doubtful amounts and tables in the pages of Invoice / Transaction Details, which stay leftovers."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from transaction_details import (
    ACTIVITY,
    AMOUNTS,
    NOTE,
    PLAIN,
    SHORT,
    is_left,
    vary,
    vary_activity,
    vary_item,
    vary_row,
)

if TYPE_CHECKING:
    from made_transactions import MadeRow

PURCHASE, TAX, DELIVERY, *OTHERS = PLAIN.rows


@pytest.mark.parametrize(
    "amount",
    [
        "-$55,10",
        "-€55,10 USD",
        "$-55,10 USD",
        "-$55.10 USD",
        "-$55,10 XXX",
        "-$55,1 USD",
        "-$,10 USD",
        "-No$ 55,10 USD",
        "-$055,10 USD",
        "-$5 5,10 USD",
        "-$55,10 Dollar",
        "-$1234,10 USD",
        "-$55,10 USD 7",
        "-$55,10 USD7",
        "-$55,10 US",
        "(-)$55,10 USD",
    ],
)
def test_gross_amount_in_another_form(amount: str) -> None:
    assert is_left(amount, vary(gross=amount))


@pytest.mark.parametrize("label", [name for name, _ in PLAIN.rows])
def test_row_in_another_form(label: str) -> None:
    amount = dict(PLAIN.rows)[label]
    without_symbol = amount.replace("$", "")
    other_currency = amount.replace("USD", "EUR")

    assert is_left(without_symbol, vary_row(label, without_symbol))
    assert is_left(other_currency, vary_row(label, other_currency))
    assert is_left(f"{label} 7", vary_row(label, amount, f"{label} 7"))
    assert is_left("Estimate", vary_row(label, amount, "Estimate"))


@pytest.mark.parametrize(
    ("label", "amount"),
    [("Sales Tax", "$3,10 USD"), ("Discount", "-$2,25 USD"), ("Net Amount", "$55,10 USD"), ("Sales Tax", "-$0,00 USD")],
)
def test_row_with_another_sign(label: str, amount: str) -> None:
    assert is_left(amount, vary_row(label, amount))


def test_rows_in_another_order() -> None:
    exchanged = (PURCHASE, DELIVERY, TAX, *OTHERS)
    repeated = (PURCHASE, TAX, TAX, DELIVERY, *OTHERS)

    assert is_left("Sales Tax", vary(rows=exchanged))
    assert is_left("Sales Tax", vary(rows=repeated))


def test_first_row_with_an_unknown_name() -> None:
    service = ("Lessons", "-$55,10 USD")

    rows = (service, *PLAIN.rows[-2:])

    assert is_left("Lessons", replace(SHORT, rows=rows))


def test_service_beside_the_usual_rows() -> None:
    service = ("Please ring twice.", "-$55,10 USD")
    with_note = replace(SHORT, fields=(*PLAIN.fields, NOTE))

    rows = (service, *PLAIN.rows[-3:])

    assert is_left("Gross Amount", replace(with_note, rows=rows))


@pytest.mark.parametrize(
    ("position", "text"),
    [
        (2, "2 Paid"),
        (2, "2 7"),
        (2, "2.5"),
        (2, "Paid"),
        (2, "1 000"),
        (3, "21,30 USD"),
        (3, "$21,30 USD 7"),
        (3, "Paid"),
        (3, "-$21,30 USD"),
        (4, "Paid"),
        (4, "$42,60 USD 7"),
        (4, "-$42,60 USD"),
    ],
)
def test_number_of_an_item_in_another_form(position: int, text: str) -> None:
    assert is_left(text, vary_item(position, text))


@pytest.mark.parametrize("position", [2, 3, 4])
def test_item_without_a_number(position: int) -> None:
    assert is_left("Pottery tile", vary_item(position, ""))


@pytest.mark.parametrize("position", [0, 1])
def test_item_without_a_text(position: int) -> None:
    assert is_left("$21,30 USD", vary_item(position, ()))


@pytest.mark.parametrize("text", ["Item # 7001 Paid", "Item # 7001 7", "Item # Paid", "7001", "SKU # 7001", "- 7"])
def test_item_id_in_another_form(text: str) -> None:
    assert is_left(text, vary_item(0, (text,)))


def test_line_that_did_not_have_to_wrap() -> None:
    assert is_left("7001", vary_item(0, ("Item # 7001", "7")))
    assert is_left("Pottery tile", vary_item(1, ("Pottery tile", "7")))
    assert is_left("Payment", vary_activity(1, ("Payment", "7")))


@pytest.mark.parametrize("left", [48.5, 124.25, 326.25, 402])
def test_stray_text_below_an_item(left: float) -> None:
    assert is_left("7", vary(extra=((left, 351, "7", 9),)))


@pytest.mark.parametrize("total", [("Estimate", "$49,05 USD"), ("Purchase Total", "-$49,05 USD")])
def test_other_total_of_the_order(total: MadeRow) -> None:
    assert is_left(total[0], vary(order_total=total))
    assert is_left(total[1], vary(order_total=total))


def test_headers_that_are_exchanged() -> None:
    order_header = ("Item ID", "Item name", "Price", "Quantity", "Subtotal")
    activity_header = ("Date", "Type", "Details", "Net amount", "Fee amount", "Gross amount")
    with_activity = replace(SHORT, activities=(ACTIVITY,))

    assert is_left("Quantity", vary(order_header=order_header))
    assert is_left("Fee amount", replace(with_activity, activity_header=activity_header))


@pytest.mark.parametrize(
    ("position", "changed", "expected"),
    [
        (0, "03/10/2031", "03/10/2031"),
        (0, "03 Oct 2031 7", "03 Oct 2031 7"),
        (1, (), "03 Oct 2031"),
        (2, ("Reversed",), "Reversed"),
        (3, (AMOUNTS[0], "", AMOUNTS[2]), "Held"),
        (3, ("$55,10 USD", "$0,00 USD", "$55,10 USD"), "Held"),
    ],
)
def test_activity_in_another_form(position: int, changed: object, expected: str) -> None:
    assert is_left(expected, vary_activity(position, changed))
