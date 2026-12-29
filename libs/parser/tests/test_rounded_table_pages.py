"""Checks invoices with the layout Rounded Table that have several pages."""

from dataclasses import replace

import pytest
from made_rounded_tables import MadeItem
from rounded_table import PLAIN, is_left, list_leftovers, list_warnings, read_fields, sell_many, vary

ON_PAGE = 13


@pytest.mark.parametrize("count", range(ON_PAGE + 1))
def test_each_number_of_items_on_one_page_is_read(count: int) -> None:
    invoice = sell_many(count)

    assert not list_warnings(invoice)
    assert len(read_fields(invoice)["items"]) == count


@pytest.mark.parametrize("count", range(19, 41, 3))
def test_a_table_goes_on_below_a_repeated_header(count: int) -> None:
    invoice = sell_many(count, page_break=18)

    names = [item["description"] for item in read_fields(invoice)["items"]]
    assert names == [f"Lantern {number}" for number in range(count)]


def test_a_footer_can_start_a_new_page() -> None:
    invoice = replace(sell_many(ON_PAGE), is_footer_on_new_page=True)

    assert read_fields(invoice)["seller"] == "\n".join(PLAIN.seller)


def test_a_footer_can_start_lower_on_a_new_page() -> None:
    invoice = replace(sell_many(ON_PAGE), is_footer_on_new_page=True, page_start=71.1)

    assert not list_warnings(invoice)


@pytest.mark.parametrize("count", range(1, 9))
def test_a_footer_can_have_any_number_of_lines(count: int) -> None:
    lines = [f"Line {number}" for number in range(count)]
    fields = read_fields(vary(seller=tuple(lines)))

    assert fields["seller"] == "\n".join(lines)


@pytest.mark.parametrize("count", range(6, 11))
def test_a_long_footer_can_follow_the_totals(count: int) -> None:
    seller = tuple(f"Line {number}" for number in range(8))
    invoice = replace(sell_many(count), seller=seller)

    assert not list_warnings(invoice)


def test_a_missing_footer_is_reported() -> None:
    invoice = vary(seller=(), contact=(), numbers=())

    assert list_warnings(invoice) == ["part_missing"]


BROKEN = sell_many(2, page_break=1)
NO_NUMBERS = MadeItem(quantity="", price="", tax="", total="")
ONLY_A_NAME = replace(NO_NUMBERS, name="\fLantern")


@pytest.mark.parametrize(
    "extra",
    [
        (48, 20, "Terms apply", 9.375),
        (48, 62, "Terms apply", 9.375),
        (200, 47.4, "Fee", 11.25),
        (500, 800, "2 / 3", 9.375),
    ],
)
def test_a_text_on_a_later_page_is_left(extra: tuple[float, float, str, float]) -> None:
    assert list_leftovers(replace(BROKEN, late_extra=(extra,)))


def test_a_name_does_not_go_on_at_the_next_page() -> None:
    invoice = vary(items=(MadeItem(), ONLY_A_NAME))

    assert is_left("Lantern", invoice)
