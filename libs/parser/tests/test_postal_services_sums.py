"""Tests of the sums of Invoice / Postal Services: what is checked, and what a mistake or a rounding causes."""

from typing import TYPE_CHECKING

import pytest
from postal_services import (
    BOTH,
    PLAIN,
    change_item,
    change_row,
    is_noticed,
    list_warnings,
    read_fields,
    replace_item,
    replace_rows,
)

if TYPE_CHECKING:
    from made_postal_services import MadeInvoice

# The places of the numbers in each kind of row, without the discounts, which are zero.
ITEM_NUMBERS = (1, 2, 3, 6, 7, 8)
RATE_NUMBERS = (1, 4, 5, 6)
OFFICE_NUMBERS = (4, 5, 6, 7)


@BOTH
@pytest.mark.parametrize("place", [0, 2])
@pytest.mark.parametrize("column", ITEM_NUMBERS)
def test_wrong_number_of_an_item(invoice: MadeInvoice, place: int, column: int) -> None:
    assert is_noticed(change_item(invoice, place, 1, column, "9.777"))


@BOTH
@pytest.mark.parametrize("place", [0, 1, 2])
@pytest.mark.parametrize("column", RATE_NUMBERS)
def test_wrong_number_of_a_rate(invoice: MadeInvoice, place: int, column: int) -> None:
    assert is_noticed(change_row(invoice, "rates", place, column, "9.777"))


@BOTH
@pytest.mark.parametrize("place", [0, 1])
@pytest.mark.parametrize("column", OFFICE_NUMBERS)
def test_wrong_number_of_an_office(invoice: MadeInvoice, place: int, column: int) -> None:
    assert is_noticed(change_row(invoice, "offices", place, column, "9.777"))


@BOTH
@pytest.mark.parametrize("place", [0, 1, 2])
def test_wrong_number_of_a_day(invoice: MadeInvoice, place: int) -> None:
    assert is_noticed(change_row(invoice, "days", place, 5, "9.777"))


@BOTH
@pytest.mark.parametrize("name", ["total", "days_total"])
def test_wrong_total(invoice: MadeInvoice, name: str) -> None:
    assert is_noticed(invoice.write(**{name: "9.777"}))


@BOTH
@pytest.mark.parametrize("table", ["items", "rates", "offices", "days"])
def test_row_is_missing_or_doubled(invoice: MadeInvoice, table: str) -> None:
    rows: list[str] = list(getattr(invoice, table))

    for place, row in enumerate(rows):
        before = rows[:place]
        after = rows[place + 1 :]
        for others in (after, [row, row, *after]):
            assert is_noticed(replace_rows(invoice, table, [*before, *others]))


@BOTH
def test_vat_of_the_taker(invoice: MadeInvoice) -> None:
    """The VAT of each rate is rounded, and its largest item takes the difference to the sum of the others."""
    assert not list_warnings(invoice)
    # 20% of 60,450 are 12,090, but the item has 12,091.
    assert read_fields(invoice)["items"][0]["vat"] == "12091"


def move_vat(invoice: MadeInvoice, change: int) -> MadeInvoice:
    """Moves some VAT from one item to another of the same rate, so that all sums stay right."""
    changes = (
        (0, 7, 12091 + change),
        (0, 8, 72541 + change),
        (1, 7, 1390 - change),
        (1, 8, 8341 - change),
    )
    for place, column, amount in changes:
        printed = f"{amount:,}".replace(",", ".")
        invoice = change_item(invoice, place, 1, column, printed)
    return invoice


@BOTH
@pytest.mark.parametrize("change", [3, 40, 700])
def test_larger_difference_of_the_vat(invoice: MadeInvoice, change: int) -> None:
    """No sum shows it, only the VAT of the items."""
    assert is_noticed(move_vat(invoice, change))


def test_price_for_a_thousand() -> None:
    first, second, *_ = read_fields(PLAIN)["items"]

    assert first["price_quantity"] == "1000"
    assert "price_quantity" not in second


@BOTH
@pytest.mark.parametrize("price", ["HUF/100 PC", "HUF/10.000 PC", "HUF/1 PC", ""])
def test_wrong_number_of_units(invoice: MadeInvoice, price: str) -> None:
    article, amounts, _ = invoice.items[0]

    assert is_noticed(replace_item(invoice, 0, article, amounts, price))


@pytest.mark.parametrize("price", ["EUR/1.000 PC", "HUF/1.000 HR", "HUF/1.000 PC Paid", "HUF/1.000", "HUF 1.000 PC"])
def test_price_in_something_else(price: str) -> None:
    article, amounts, _ = PLAIN.items[0]

    assert is_noticed(replace_item(PLAIN, 0, article, amounts, price))


@BOTH
def test_line_about_the_price_at_another_item(invoice: MadeInvoice) -> None:
    article, amounts, _ = invoice.items[1]

    assert is_noticed(replace_item(invoice, 1, article, amounts, "HUF/1.000 TRIP"))


@pytest.mark.parametrize(
    ("printed", "codes"),
    [
        ("80.881", set()),
        ("80.880", {"rounding_difference"}),
        ("80.700", {"amounts_do_not_add_up"}),
    ],
)
def test_gross_values_of_an_office(printed: str, codes: set[str]) -> None:
    """Below the reduced value by one unit is usual. The code of a warning tells a rounding from a mistake."""
    changed = change_row(PLAIN, "offices", 0, 5, printed)

    assert set(list_warnings(changed)) == codes


@pytest.mark.parametrize(
    ("printed", "code"),
    [("80.881", "rounding_difference"), ("80.700", "amounts_do_not_add_up")],
)
def test_reduced_gross_values(printed: str, code: str) -> None:
    """A few units between the post offices and the total are a rounding and no mistake."""
    changed = change_row(PLAIN, "offices", 0, 7, printed)

    assert set(list_warnings(changed)) == {code}


@pytest.mark.parametrize("quantity", ["100", "1000"])
def test_tolerance_does_not_grow(quantity: str) -> None:
    article, _, price = PLAIN.items[4]
    amounts = f"PC|{quantity}|640|640|0|0|640|32|672"

    assert is_noticed(replace_item(PLAIN, 4, article, amounts, price))
