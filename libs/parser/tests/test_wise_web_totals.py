"""Tests of the currency, the sums and the labels of the totals of Invoice / Wise Web, with made-up invoices."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only
from wise_web import FOREIGN, PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

if TYPE_CHECKING:
    from made_invoices import MadeInvoice

    Rows = tuple[tuple[str, str], ...]

UNCLEAR_AMOUNTS = ("5 CHF", "$ 5 CHF", "$ five", "$.50", "kr.50", "$~5", "($)5", "$ -5-", "-$ 5")
ROWS = PLAIN.rows
ROWS_WITHOUT_SHIPPING = ROWS[:-1]
BELOW_RATE = ROWS[3:]
WITH_HIGHER_RATE = (*ROWS[:2], ("(TAX RATE)", "11 %"), *BELOW_RATE)
SUBTOTAL = ROWS[0]
NO_RATE = ("(TAX RATE)", "0 %")
NO_TAX = ("TAX", "$ 0")
NO_SHIPPING = ("SHIPPING", "$ 0")
FOREIGN_ROWS = MappingProxyType(dict(FOREIGN.rows))
CHEAPER = ("INVOICE TOTAL", "US$ 90.75")


def print_like(total: str) -> MadeInvoice:
    """Prints every amount with the symbol of the total."""
    rows = []
    for label, amount in ROWS:
        number = amount.removeprefix("$ ")
        printed = amount if number == amount else total.replace("95.75", number)
        rows.append((label, printed))
    return replace(PLAIN, rows=tuple(rows), total=("INVOICE TOTAL", total))


@pytest.mark.parametrize("total", ["US$ 95.75", "CA$ 95.75", "SG$ 95.75"])
def test_rows_may_have_the_short_form_of_the_symbol(total: str) -> None:
    fields = read_fields(replace(PLAIN, total=("INVOICE TOTAL", total)))

    assert fields["subtotal"] == "92.50"


@pytest.mark.parametrize(
    ("printed", "currency"),
    [("95.75 CHF", "CHF"), ("CA$ 95.75", "CAD"), ("US$ 95.75", "USD")],
)
def test_currency(printed: str, currency: str) -> None:
    fields = read_fields(print_like(printed))

    assert fields["currency"] == currency
    assert fields["total"] == "95.75"


@pytest.mark.parametrize(
    ("printed", "symbol"),
    [
        ("$ 95.75", "$"),
        ("kr 95.75", "kr"),
        ("kr. 95.75", "kr."),
        ("95.75 kr.", "kr."),
        ("F CFA 95.75", "F CFA"),
        ("95.75 ABC", "ABC"),
    ],
)
def test_unclear_currency_is_empty(printed: str, symbol: str) -> None:
    changed = print_like(printed)
    fields = read_fields(changed)

    assert fields["currency"] is None
    assert fields["currency_symbol"] == symbol
    assert only(read_complete(changed).warnings).code == "ambiguous_currency"


@pytest.mark.parametrize("amount", UNCLEAR_AMOUNTS)
def test_row_with_an_unclear_amount_is_a_leftover(amount: str) -> None:
    rows = (*ROWS_WITHOUT_SHIPPING, ("SHIPPING", amount))

    assert list_leftovers(replace(PLAIN, rows=rows)) == ["SHIPPING", amount]


@pytest.mark.parametrize(
    ("changed", "message"),
    [
        (
            replace(PLAIN, items=(("Chair", "40", "2", "92.5"),)),
            "The unit cost of item 1 times its quantity is 80.00, but its amount is 92.50.",
        ),
        (
            replace(PLAIN, items=(("Chair", "40", "2", "80"),)),
            "The rows above the subtotal add up to 80.00, but the subtotal is ",
        ),
        (replace(PLAIN, rows=WITH_HIGHER_RATE), "The tax rate of the subtotal and the discount gives "),
        (replace(PLAIN, total=("INVOICE TOTAL", "US$ 95.77")), "The amounts add up to "),
    ],
    ids=["item", "subtotal", "tax", "total"],
)
def test_wrong_amounts_cause_a_warning(changed: MadeInvoice, message: str) -> None:
    warning = only(read_complete(changed).warnings)

    assert warning.code == "amounts_do_not_add_up"
    assert warning.message.startswith(message)


def test_unknown_label_of_a_total_that_adds_up() -> None:
    answer = read_complete(replace(PLAIN, total=("TO PAY", "US$ 95.75")))

    assert only(answer.warnings).text == "TO PAY"


def test_unknown_label_of_a_total_that_does_not_add_up() -> None:
    changed = replace(PLAIN, total=("DEPOSIT DUE", "US$ 50"))

    assert list_leftovers(changed) == ["DEPOSIT DUE", "US$ 50"]


def test_wrong_total_is_not_corrected() -> None:
    fields = read_fields(replace(PLAIN, total=("INVOICE TOTAL", "US$ 1,095.77")))

    assert fields["total"] == "1095.77"


FIRST = ((0, "$ 0"), (0, "$ 5"))
LAST = ((5, "$ 0"), (5, "$ 5"), (5, "3 %"))


@pytest.mark.parametrize(("place", "amount"), FIRST + LAST)
def test_additional_row_is_a_leftover(amount: str, place: int) -> None:
    rows = list(ROWS)
    rows.insert(place, ("DEPOSIT", amount))
    changed = replace(PLAIN, rows=tuple(rows))

    assert list_leftovers(changed) == ["DEPOSIT", amount]


def test_percentage_above_the_totals_is_a_leftover() -> None:
    changed = replace(PLAIN, rows=(("DEPOSIT", "3 %"), *ROWS))

    # The totals start with an amount, so the label beside the percentage is above them.
    assert list_leftovers(changed) == ["TERMS", "DEPOSIT", "3 %"]


@pytest.mark.parametrize(
    ("rows", "leftovers", "total"),
    [
        ((SUBTOTAL, ("PACKING", "$ 7.50"), NO_RATE, NO_TAX, NO_SHIPPING), ["PACKING", "$ 7.50"], "US$ 100"),
        ((SUBTOTAL, NO_RATE, NO_TAX, ("PAID", "$ -50")), ["PAID", "$ -50"], "US$ 42.50"),
        ((SUBTOTAL, NO_RATE, NO_TAX, ("LATE FEE", "$ 7.50")), ["LATE FEE", "$ 7.50"], "US$ 100"),
        ((*ROWS_WITHOUT_SHIPPING, ("DELIVERY", "$ 5")), ["DELIVERY", "$ 5"], "US$ 95.75"),
    ],
    ids=["packing", "paid", "late fee", "delivery"],
)
def test_unknown_label_beside_known_ones(rows: Rows, leftovers: list[str], total: str) -> None:
    changed = replace(PLAIN, rows=rows, total=("INVOICE TOTAL", total))

    assert list_leftovers(changed) == leftovers


def test_unknown_rows_above_a_known_total() -> None:
    changed = replace(PLAIN, rows=FOREIGN.rows, bank=())

    assert len(list_leftovers(changed)) == 10


def test_unknown_labels_are_read_by_their_sum() -> None:
    assert read_fields(FOREIGN) == read_fields(PLAIN)


def test_shared_word_does_not_tell_the_language() -> None:
    # Spanish has this word too, and the header has "Description" like a French one.
    rows = (SUBTOTAL, *FOREIGN.rows[1:])

    assert read_fields(replace(FOREIGN, rows=rows)) == read_fields(PLAIN)


@pytest.mark.parametrize(
    "known",
    [
        replace(FOREIGN, title=PLAIN.title),
        replace(FOREIGN, labels=("INVOICE NUMBER", *FOREIGN.labels[1:])),
        replace(FOREIGN, labels=(*FOREIGN.labels[:5], "PURCHASE ORDER")),
        replace(FOREIGN, header=(*FOREIGN.header[:3], "Amount")),
        replace(FOREIGN, total=("INVOICE TOTAL", "US$ 95.75")),
        replace(FOREIGN, terms=PLAIN.terms),
        replace(FOREIGN, bank=PLAIN.bank),
    ],
    ids=["title", "first row", "second row", "table", "total", "terms", "bank details"],
)
def test_one_known_label_tells_the_language(known: MadeInvoice) -> None:
    leftovers = list_leftovers(known)

    assert {text for row in FOREIGN.rows for text in row} <= set(leftovers)


@pytest.mark.parametrize(
    ("changes", "total"),
    [
        ({"REBATE": "$ 10"}, "US$ 117.75"),
        ({"DELIVERY": "$ -5"}, "US$ 85.75"),
        ({"DELIVERY": "$ 0"}, "US$ 90.75"),
        ({"DELIVERY": "$ 5"}, "US$ 97"),
    ],
    ids=["positive discount", "negative shipping", "zero", "wrong sum"],
)
def test_unknown_labels_without_a_certain_sum(changes: dict[str, str], total: str) -> None:
    rows = tuple((FOREIGN_ROWS | changes).items())
    leftovers = list_leftovers(replace(FOREIGN, rows=rows, total=("TO PAY", total)))

    assert set(changes) <= set(leftovers)
    assert set(changes.values()) <= set(leftovers)


def test_more_unknown_labels_than_fields_are_leftovers() -> None:
    changed = replace(PLAIN, rows=(("SOMETHING", "$ 1"),) * 6)

    assert len(list_leftovers(changed)) == 12


@pytest.mark.parametrize("amount", ["No$ 5", "CA$ 5", "5 USD", "kr 5"])
def test_amount_with_another_symbol_than_the_total(amount: str) -> None:
    rows = (*ROWS_WITHOUT_SHIPPING, ("SHIPPING", amount))

    assert list_leftovers(replace(PLAIN, rows=rows)) == ["SHIPPING", amount]


def test_missing_required_row() -> None:
    changed = replace(PLAIN, rows=ROWS_WITHOUT_SHIPPING, total=CHEAPER)
    answer = read_incomplete(changed)

    assert not answer.leftovers
    assert answer.failure == "The data does not fit the output model: shipping: Field required"
