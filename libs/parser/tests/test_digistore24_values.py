"""Tests of the amounts and dates of Invoice / Digistore24, and of texts that stand beside a value."""

from typing import TYPE_CHECKING

import pytest
from digistore24 import PLAIN, list_leftovers, read_fields, read_incomplete, vary
from made_sales import PAGE_BREAK, MadeItem, MadeSale
from made_statements import measure

if TYPE_CHECKING:
    from made_sales import ExtraText

_, CLAY = PLAIN.items
# It ends less than one font size before a price.
LONG_WORD = "W" * 27 + "iii"
UNIT_PRICE_END = 381.7
QUANTITY_END = 465.8
TOTAL_END = 550


def with_item(unit_price: str, quantity: str, total: str) -> MadeSale:
    item: MadeItem = ("7001", ("Pottery lesson",), unit_price, quantity, total)
    return vary(items=(item,))


def end_at(right: float, baseline: float, text: str) -> ExtraText:
    """Places a text of the usual size whose right edge is here."""
    left = right - measure(text, 8)
    return left, baseline, text, 8


@pytest.mark.parametrize("printed", ["23/05/2031", "02/30/2031", "5/3/2031", "05.03.2031", "05/23/31", "23 Mai 2031"])
def test_unclear_date_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(day=printed)) == [printed]
    service_date = (4, f"Date of service performance: {printed}")
    assert printed in list_leftovers(vary(notes=(service_date,)))


@pytest.mark.parametrize(
    "printed",
    [
        "$ 19.90",
        "No$ 19.90",
        "19.90",
        "USD 19.90",
        "XYZ 19.90",
        "EUR 19,90",
        "EUR 1.234",
        "EUR 19",
        "EUR .50",
        "EUR - 19.90",
        "EUR 1234.50",
        "19.90 EUR",
    ],
)
def test_unclear_discount_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(discount=("Discount", "", printed))) == [printed]


@pytest.mark.parametrize(
    ("unit_price", "quantity", "total"),
    [
        ("EUR 1.234", "2", "EUR 2,468.00"),
        ("EUR 2.00", "1.500", "EUR 3,000.00"),
        ("EUR 2,00", "1", "EUR 2.00"),
        ("EUR 2.0", "1", "EUR 2.00"),
        ("USD 2.00", "1", "EUR 2.00"),
        ("EUR 2.00", "one", "EUR 2.00"),
        ("EUR 2.00", "1", "2.00"),
    ],
)
def test_unclear_number_of_an_item_is_a_leftover(unit_price: str, quantity: str, total: str) -> None:
    answer = read_incomplete(with_item(unit_price, quantity, total))

    assert "unit_price" not in str(answer.data)


@pytest.mark.parametrize(
    ("unit_price", "quantity", "total"),
    [("EUR 1.234", "2", "EUR 2.47"), ("EUR 2.00", "1.500", "EUR 3.00"), ("EUR 0.0125", "3,000", "EUR 37.50")],
)
def test_three_decimals_that_fit_the_total(unit_price: str, quantity: str, total: str) -> None:
    row = {
        "product_number": "7001",
        "description": "Pottery lesson",
        "unit_price": unit_price.removeprefix("EUR "),
        "quantity": quantity.replace(",", ""),
        "total_price": total.removeprefix("EUR "),
    }

    assert read_fields(with_item(unit_price, quantity, total))["items"] == [row]


@pytest.mark.parametrize(
    "numbers",
    [
        ("", "2", "EUR 80.00"),
        ("EUR 40.00", "", "EUR 80.00"),
        ("EUR 40.00", "2", ""),
        ("", "", ""),
    ],
    ids=["unit price", "quantity", "total", "all"],
)
def test_item_without_all_numbers_is_a_leftover(numbers: tuple[str, str, str]) -> None:
    item: MadeItem = ("7003", ("Glaze",), *numbers)

    assert "Glaze" in list_leftovers(vary(items=(item, CLAY)))
    assert "Glaze" in list_leftovers(vary(items=(CLAY, item)))


def test_description_that_touches_the_unit_price() -> None:
    item: MadeItem = ("7001", (LONG_WORD,), "EUR 40.00", "2", "EUR 80.00")

    assert f"{LONG_WORD} EUR 40.00" in list_leftovers(vary(items=(item, CLAY)))


@pytest.mark.parametrize(
    "extra",
    [
        end_at(UNIT_PRICE_END, 281.55, "0"),
        end_at(QUANTITY_END, 281.55, "0"),
        end_at(TOTAL_END, 281.55, "5"),
        (45.4, 281.55, "77", 8),
        (250, 281.55, "5.00", 8),
        (430, 271.55, "ca.", 8),
        (300, 341.6, "5", 8),
        (45.4, 341.6, "Paid", 8),
        (200, 107.7, "Paid", 8),
        (150, 221.5, "Paid", 8),
        (200, 391.55, "Paid", 8),
        (200, 471.55, "Paid", 8),
        (45.4, 486.55, "Paid", 8),
        (45.4, 160, "Paid", 8),
        (428.3, 54, "Paid", 7),
        (185, 281.55, "Paid", 7),
        (185, 441.55, "Paid", 6),
        (45.4, 340, "5", 8),
        (401, 744, "Paid", 6),
        (300, 815, "Paid", 6),
        (20, 15, "5/23/31, 10:15 AM", 8),
        (20, 835, "https://sale.example/print", 8),
        (560, 835, "1/1", 8),
    ],
)
def test_foreign_text_is_a_leftover(extra: ExtraText) -> None:
    leftovers = list_leftovers(vary(extra=(extra,)))

    assert extra[2] in " ".join(leftovers)


def test_smaller_text_in_an_empty_column_is_a_leftover() -> None:
    item: MadeItem = ("", ("Clay",), "EUR 6.50", "3", "EUR 19.50")
    extra = (45.4, 271.55, "Paid", 7)

    assert "Paid" in list_leftovers(vary(items=(item,), extra=(extra,)))


def test_text_over_an_address_is_a_leftover() -> None:
    extra = (45.4, 113, "Paid", 8)

    assert "buyer" not in read_incomplete(vary(extra=(extra,))).data


def test_text_on_a_later_page_is_a_leftover() -> None:
    description = ("Pottery lesson", PAGE_BREAK, "for two people")
    item: MadeItem = ("7001", description, "EUR 40.00", "2", "EUR 80.00")
    extra = (45.4, 35.5, "77", 8)
    changed = vary(items=(item, CLAY), late_extra=(extra,))

    assert "77" in list_leftovers(changed)


def test_other_details_of_the_seller_on_a_later_page() -> None:
    notes = (*PLAIN.notes, (1, f"{PAGE_BREAK}More text"))
    extra = (290, 759, "Paid", 6)

    assert "Paid" in list_leftovers(vary(notes=notes, late_extra=(extra,)))
