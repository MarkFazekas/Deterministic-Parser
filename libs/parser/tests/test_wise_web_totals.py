"""Tests of the currency, the sums and the labels of the totals of Invoice / Wise Web, with made-up invoices."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from checks import only
from wise_web import PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

if TYPE_CHECKING:
    from made_invoices import MadeInvoice

ROWS = PLAIN.rows
ROWS_WITHOUT_SHIPPING = ROWS[:-1]
BELOW_RATE = ROWS[3:]
WITH_HIGHER_RATE = (*ROWS[:2], ("(TAX RATE)", "11 %"), *BELOW_RATE)
CHEAPER = ("INVOICE TOTAL", "US$ 90.75")


@pytest.mark.parametrize(
    ("printed", "currency"),
    [("95.75 CHF", "CHF"), ("CA$ 95.75", "CAD"), ("US$ 95.75", "USD")],
)
def test_currency(printed: str, currency: str) -> None:
    fields = read_fields(replace(PLAIN, total=("INVOICE TOTAL", printed)))

    assert fields["currency"] == currency
    assert fields["total"] == "95.75"


@pytest.mark.parametrize(
    ("printed", "symbol"),
    [("$ 95.75", "$"), ("kr 95.75", "kr"), ("F CFA 95.75", "F CFA"), ("95.75 ABC", "ABC")],
)
def test_unclear_currency_is_empty(printed: str, symbol: str) -> None:
    changed = replace(PLAIN, total=("INVOICE TOTAL", printed))
    fields = read_fields(changed)

    assert fields["currency"] is None
    assert fields["currency_symbol"] == symbol
    assert only(read_complete(changed).warnings).code == "ambiguous_currency"


@pytest.mark.parametrize("amount", ["5 CHF", "$ 5 CHF", "$ five"])
def test_row_with_an_unclear_amount_is_a_leftover(amount: str) -> None:
    rows = (*ROWS_WITHOUT_SHIPPING, ("SHIPPING", amount))

    assert list_leftovers(replace(PLAIN, rows=rows)) == ["SHIPPING", amount]


@pytest.mark.parametrize(
    ("changed", "message"),
    [
        (replace(PLAIN, items=(("Chair", "40", "2", "92.5"),)), "The amount of item 1 is not"),
        (replace(PLAIN, items=(("Chair", "40", "2", "80"),)), "The items do not add up to the subtotal."),
        (replace(PLAIN, rows=WITH_HIGHER_RATE), "The tax is not the tax rate"),
        (replace(PLAIN, total=("INVOICE TOTAL", "US$ 95.77")), "The amounts do not add up to the total."),
    ],
    ids=["item", "subtotal", "tax", "total"],
)
def test_wrong_amounts_cause_a_warning(changed: MadeInvoice, message: str) -> None:
    warning = only(read_complete(changed).warnings)

    assert warning.code == "amounts_do_not_add_up"
    assert warning.message.startswith(message)


def test_wrong_total_is_not_corrected() -> None:
    fields = read_fields(replace(PLAIN, total=("INVOICE TOTAL", "US$ 1,095.77")))

    assert fields["total"] == "1095.77"


@pytest.mark.parametrize("amount", ["$ 0", "$ 5", "3 %"])
@pytest.mark.parametrize("place", [0, 5], ids=["first", "last"])
def test_additional_row_is_a_leftover(amount: str, place: int) -> None:
    rows = list(ROWS)
    rows.insert(place, ("DEPOSIT", amount))
    changed = replace(PLAIN, rows=tuple(rows))

    assert list_leftovers(changed) == ["DEPOSIT", amount]


def test_unknown_label_needs_a_correct_sum() -> None:
    rows = (*ROWS_WITHOUT_SHIPPING, ("DELIVERY", "$ 5"))
    changed = replace(PLAIN, rows=rows, total=("INVOICE TOTAL", "US$ 97"))

    assert list_leftovers(changed) == ["DELIVERY", "$ 5"]


def test_unknown_label_of_zero_is_a_leftover() -> None:
    rows = (*ROWS_WITHOUT_SHIPPING, ("DELIVERY", "$ 0"))
    changed = replace(PLAIN, rows=rows, total=CHEAPER)

    assert list_leftovers(changed) == ["DELIVERY", "$ 0"]


def test_more_unknown_labels_than_fields_are_leftovers() -> None:
    changed = replace(PLAIN, rows=(("SOMETHING", "$ 1"),) * 6)

    assert len(list_leftovers(changed)) == 12


def test_missing_required_row() -> None:
    changed = replace(PLAIN, rows=ROWS_WITHOUT_SHIPPING, total=CHEAPER)
    answer = read_incomplete(changed)

    assert not answer.leftovers
    assert answer.failure == "The data does not fit the output model: shipping: Field required"
