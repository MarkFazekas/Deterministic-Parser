"""Tests of the totals of Invoice / Wise Classic, with made-up invoices."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from checks import list_sum_warnings
from wise_classic import FOREIGN, PLAIN, change_chair, list_leftovers, read_complete, read_fields, read_incomplete

if TYPE_CHECKING:
    from made_classic_invoices import ClassicInvoice

SUBTOTAL, DISCOUNT, RATE, TAX = PLAIN.rows
UNKNOWN_ROWS = FOREIGN.rows
WRONG_DECIMALS = ("$8", "$8.2", "$8.250", "$.25", "$ .25", "$8,25")
WRONG_SYMBOLS = ("8.25", "$ 8.25", "$8.25 CR", "No$8.25", "CHF 8.25", "$-8.25")


@pytest.mark.parametrize(
    ("symbol", "decimals", "currency"),
    [
        ("CHF ", ".00", "CHF"),
        ("CA$", ".00", "CAD"),
        ("kr. ", ".00", None),
        ("JPY ", "", "JPY"),
    ],
)
def test_currency(symbol: str, decimals: str, currency: str | None) -> None:
    amount = f"{symbol}5{decimals}"
    changed = replace(
        PLAIN,
        items=(("Cushion", amount, "1", amount),),
        rows=(
            ("SUBTOTAL", amount),
            ("(TAX RATE)", "0%"),
            ("TAX", f"{symbol}0{decimals}"),
        ),
        total=("INVOICE TOTAL", amount),
    )
    fields = read_fields(changed)

    assert fields["currency"] == currency
    assert fields["currency_symbol"] == symbol.strip()
    assert fields["total"] == f"5{decimals}"


@pytest.mark.parametrize("total", ["$90.7", "KWD 90.75", "90.75", "$ 90.75"])
def test_unclear_total(total: str) -> None:
    changed = replace(PLAIN, total=("INVOICE TOTAL", total))

    assert read_incomplete(changed).failure == "SchemaError: The total is missing"


@pytest.mark.parametrize("amount", WRONG_DECIMALS + WRONG_SYMBOLS)
def test_row_with_an_unclear_amount_is_a_leftover(amount: str) -> None:
    changed = replace(PLAIN, rows=(SUBTOTAL, DISCOUNT, RATE, ("TAX", amount)))

    assert list_leftovers(changed) == ["TAX", amount]


@pytest.mark.parametrize("row", [("DISCOUNT", "$10.00"), ("DISCOUNT", "10%")])
def test_discount_without_its_sign_is_a_leftover(row: tuple[str, str]) -> None:
    changed = replace(PLAIN, rows=(SUBTOTAL, row, RATE, TAX))

    assert list_leftovers(changed) == list(row)


@pytest.mark.parametrize("rate", ["10", "-10%", "$10.00"])
def test_unclear_tax_rate_is_a_leftover(rate: str) -> None:
    row = ("(TAX RATE)", rate)
    changed = replace(PLAIN, rows=(SUBTOTAL, DISCOUNT, row, TAX))

    assert list_leftovers(changed) == list(row)


@pytest.mark.parametrize("label", ["HANDLING", "DEPOSIT", "LATE FEE"])
@pytest.mark.parametrize(
    ("amount", "place"),
    [
        ("$5.00", 0),
        ("$5.00", 2),
        ("$5.00", 4),
        ("$0.00", 4),
        ("3%", 1),
        ("3%", 4),
    ],
)
def test_additional_row_is_a_leftover(label: str, amount: str, place: int) -> None:
    rows = list(PLAIN.rows)
    rows.insert(place, (label, amount))

    changed = replace(PLAIN, rows=tuple(rows))

    assert list_leftovers(changed) == [label, amount]


@pytest.mark.parametrize(
    "rows",
    [
        (("TAX", "$92.50"), DISCOUNT, RATE, ("SUBTOTAL", "$8.25")),
        (SUBTOTAL, ("TAX", "-$10.00"), RATE, ("DISCOUNT", "$8.25")),
        (SUBTOTAL, SUBTOTAL, RATE, TAX),
    ],
    ids=["subtotal and tax", "discount and tax", "twice"],
)
def test_rows_in_another_order_are_leftovers(rows: tuple[tuple[str, str], ...]) -> None:
    printed = [text for row in rows for text in row]

    assert list_leftovers(replace(PLAIN, rows=rows)) == printed


def test_unknown_label_of_the_total_is_a_leftover() -> None:
    total = ("AMOUNT PAID", "$90.75")

    assert list_leftovers(replace(PLAIN, total=total)) == list(total)


def test_wrong_total_causes_a_warning() -> None:
    answer = read_complete(replace(PLAIN, total=("INVOICE TOTAL", "$91.75")))

    assert answer.data.model_dump(mode="json")["total"] == "91.75"
    assert answer.warnings[-1].message == "The amounts add up to 90.75, but the total is 91.75."


@pytest.mark.parametrize("line", [".75", "1.75", "0"])
def test_total_goes_on_only_if_its_line_is_full(line: str) -> None:
    changed = replace(PLAIN, total=("INVOICE TOTAL", "$90", line))

    assert read_incomplete(changed).failure == "SchemaError: The total is missing"


def test_unknown_rows_beside_known_labels() -> None:
    changed = replace(PLAIN, rows=UNKNOWN_ROWS, total=FOREIGN.total)
    printed = [text for row in UNKNOWN_ROWS for text in row]

    assert list_leftovers(changed) == [*printed, *FOREIGN.total]


def test_unknown_labels_are_read_by_their_sum() -> None:
    assert read_fields(FOREIGN) == read_fields(PLAIN)


@pytest.mark.parametrize(
    "changed",
    [
        replace(FOREIGN, total=("TO PAY", "$91.75")),
        replace(FOREIGN, rows=(*UNKNOWN_ROWS[:3], ("PAID", "-$8.25"))),
        replace(FOREIGN, rows=(*UNKNOWN_ROWS, ("PAID", "$0.00"))),
        replace(FOREIGN, rows=UNKNOWN_ROWS[:2]),
    ],
    ids=["wrong sum", "other row", "additional row", "missing rows"],
)
def test_unknown_labels_without_a_certain_sum(changed: ClassicInvoice) -> None:
    printed = [text for row in changed.rows for text in row]

    assert list_leftovers(changed) == [*printed, *changed.total]


@pytest.mark.parametrize("place", range(4))
def test_an_unclear_amount_is_no_zero(place: int) -> None:
    rows = list(PLAIN.rows)
    label, amount = rows[place]
    rows[place] = (label, f"{amount}7x")

    assert not list_sum_warnings(read_incomplete(replace(PLAIN, rows=tuple(rows))))


def test_an_unclear_item_is_not_missing_in_the_sum() -> None:
    invoice = change_chair("$40.00", "2", "$80.0")
    answer = read_incomplete(invoice)

    assert not answer.failure
    assert not list_sum_warnings(answer)
