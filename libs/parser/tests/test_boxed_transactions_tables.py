"""Tests of doubtful tables and texts in version 0002 of Invoice / Transaction Details, which stay leftovers."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from boxed_transactions import PLAIN, is_left, vary, vary_item, vary_row
from made_boxed_transactions import CELL_COLUMNS
from made_transactions import PAGE_BREAK

if TYPE_CHECKING:
    from made_transactions import MadeRow

# Tables


@pytest.mark.parametrize(
    "amount",
    ["-€55,10 USD", "$-55,10 USD", "-$55,10 XXX", "-$55.10 USD", "-$55,1 USD", "-$55,10 US", "-No$ 55,10 USD"],
)
def test_gross_amount_in_another_form(amount: str) -> None:
    assert is_left(amount, vary(gross=amount))


@pytest.mark.parametrize("label", [name for name, _ in PLAIN.rows])
def test_row_in_another_form(label: str) -> None:
    amount = dict(PLAIN.rows)[label]
    other_currency = amount.replace("USD", "EUR")

    assert is_left(other_currency, vary_row(label, other_currency))
    assert is_left("Estimate", vary_row(label, amount, "Estimate"))
    assert is_left(f"{label} 7", vary_row(label, amount, f"{label} 7"))


@pytest.mark.parametrize(
    ("label", "amount"),
    [
        ("Purchase Total", "$49,05 USD"),
        ("Purchase Total", "-$1249,05 USD"),
        ("Sales Tax", "$3,10 USD"),
        ("Discount", "-$2,25 USD"),
        ("Net Amount", "$55,10 USD"),
        ("Sales Tax", "-$0,00 USD"),
    ],
)
def test_row_with_another_sign(label: str, amount: str) -> None:
    assert is_left(amount, vary_row(label, amount))


@pytest.mark.parametrize("position", [2, 3, 4])
def test_item_without_a_number(position: int) -> None:
    assert is_left("Pottery tile", vary_item(position, ""))


@pytest.mark.parametrize(
    ("position", "text"),
    [(2, "2 Paid"), (2, "1 000"), (3, "$21,30 USD 7"), (4, "-$42,60 USD")],
)
def test_number_of_an_item_in_another_form(position: int, text: str) -> None:
    assert is_left(text, vary_item(position, text))


@pytest.mark.parametrize("text", ["Item # 7001 7", "Item # Paid", "7001"])
def test_item_id_in_another_form(text: str) -> None:
    assert is_left(text, vary_item(0, (text,)))


def test_line_that_did_not_have_to_wrap() -> None:
    assert is_left("7001", vary_item(0, ("Item # 7001", "7")))
    assert is_left("Pottery tile", vary_item(1, ("Pottery tile", "7")))


@pytest.mark.parametrize("left", CELL_COLUMNS)
@pytest.mark.parametrize("top", [329, 337, 353])
def test_stray_text_near_an_item(left: float, top: float) -> None:
    assert is_left("7", vary(extra=((left, top, "7", 9),)))


@pytest.mark.parametrize("total", [("Estimate", "$49,05 USD"), ("Purchase Total", "-$49,05 USD")])
def test_other_total_of_the_order(total: MadeRow) -> None:
    assert is_left(total[0], vary(order_total=total))


def test_headers_that_are_exchanged() -> None:
    header = ("Item ID", "Item name", "Price", "Quantity", "Subtotal")

    assert is_left("Quantity", vary(order_header=header))


# Texts


@pytest.mark.parametrize("name", ["address_heading", "order_heading", "rows_heading", "page_title", "contact_label"])
def test_other_heading(name: str) -> None:
    assert is_left("Refund details", vary(**{name: "Refund details"}))


@pytest.mark.parametrize("line", ["See transaction id 5", "Date: 5", "Memo"])
def test_known_label_in_the_address(line: str) -> None:
    assert is_left(line, vary(address=("Sam Placeholder", line, "Nowhere")))


@pytest.mark.parametrize("line", ["Number 17 was sent.", "Carrier: Test.", "Sent"])
def test_data_about_a_parcel(line: str) -> None:
    assert is_left(line, vary(tracking=(line,)))


@pytest.mark.parametrize("line", ["Paid", "7", "12.50", "VAT ID: 17", "2031-10-04"])
def test_unknown_contact(line: str) -> None:
    assert is_left(line, vary(receiver=("Maple Test Goods", line)))


@pytest.mark.parametrize("name", ["address", "receiver"])
def test_stray_text_at_the_top_of_a_page(name: str) -> None:
    text = ("Maple Test Goods", f"{PAGE_BREAK}Stray")

    assert is_left("Stray", vary(items=(), **{name: text}))


def test_text_in_the_margin_of_the_next_page() -> None:
    stray = (48.75, 12, "Paid", 9)

    made = vary(help_text=PAGE_BREAK + PLAIN.help_text)

    assert is_left("Paid", replace(made, late_extra=(stray,)))


def test_heading_of_the_later_design() -> None:
    heading = (48.75, 760, "Memo", 10)
    memo = (48.75, 780.3, "Two tiles", 9)

    assert is_left("Two tiles", vary(extra=(heading, memo)))
