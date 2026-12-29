"""Tests of the rows of the table of alza."""

from typing import Any

import pytest
from alza import KITE, change_number, list_leftovers, list_warnings, read_fields, vary, vary_row
from made_alza import PAGE_BREAK, PRICE_CUT, MadeInvoice, MadeRow

FULL_NAME = "Paper kite with a very long tail and a"


def print_amount(cents: int) -> str:
    """Prints an amount as the layout does."""
    whole = abs(cents) // 100
    rest = abs(cents) % 100
    thousands = f"{whole:,}".replace(",", " ")
    sign = "-" if cents < 0 else ""
    return f"{sign}{thousands},{rest:02}"


def read_first_item(invoice: MadeInvoice) -> dict[str, Any]:
    items = read_fields(invoice)["items"]
    return dict(items[0])


def make_single_row(quantity: str, unit_price: int, net: int) -> MadeInvoice:
    """Makes a document with one row, whose VAT is 20 %, and with the sums that belong to it."""
    vat = net // 5
    gross = net + vat
    amounts = [print_amount(amount) for amount in (unit_price, net, vat)]
    numbers = (quantity, *amounts, "20", print_amount(gross), "24")
    summary = [print_amount(abs(amount)) for amount in (net, vat)]
    to_pay = round(gross, -3)
    return vary(
        rows=(MadeRow(numbers=numbers),),
        gross_total=f"{print_amount(gross)} HUF",
        rounding=f"{print_amount(to_pay - gross)} HUF",
        total=f"{print_amount(to_pay)} HUF",
        rates=(("20 %", *summary),),
    )


@pytest.mark.parametrize(
    ("lines", "code"),
    [
        (("KT580058", "7"), "KT5800587"),
        (("ABCDEF", "GHI-8"), "ABCDEFGHI-8"),
        (("KT-5800-", "TAIL-580"), "KT-5800-TAIL-580"),
        (("ABC_DEF", "_F12"), "ABC_DEF_F12"),
        (("KITE",), "KITE"),
    ],
)
def test_broken_code_comes_back_whole(lines: tuple[str, ...], code: str) -> None:
    assert read_first_item(vary_row(code=lines))["code"] == code


@pytest.mark.parametrize(
    "lines",
    [
        ("KT58", "58"),
        ("KT58", "CUT"),
        ("KT5800", "7"),
        ("KT58", "", "9"),
    ],
)
def test_text_below_a_code_with_space_is_not_joined(lines: tuple[str, ...]) -> None:
    leftovers = list_leftovers(vary_row(code=lines))

    assert {"KT58", "KT5800"} & set(leftovers)
    assert lines[-1] in leftovers


@pytest.mark.parametrize(
    "code",
    [
        "K T58",
        "KT58 7",
        "1/6/2032",
    ],
)
def test_code_of_another_form_is_left_over(code: str) -> None:
    leftovers = list_leftovers(vary_row(code=(code,)))

    assert any(leftover.startswith(code) for leftover in leftovers)


def test_long_name_goes_on_below() -> None:
    lines = (FULL_NAME, "string that is longer")

    item = read_first_item(vary_row(name=lines))

    assert item["name"] == "\n".join(lines)


@pytest.mark.parametrize(
    "lines",
    [
        ("Paper kite", "with a tail"),
        (FULL_NAME, "7"),
        ("Paper kite", "Total:"),
    ],
)
def test_text_below_a_name_with_space_is_not_joined(lines: tuple[str, ...]) -> None:
    assert set(lines) <= set(list_leftovers(vary_row(name=lines)))


@pytest.mark.parametrize(
    ("place", "printed"),
    [
        (0, ""),
        (0, "0"),
        (0, "2,5"),
        (0, "2.000"),
        (0, "2 7"),
        (1, ""),
        (1, "1 500"),
        (1, "1500,00"),
        (1, "1.500,00"),
        (2, ""),
        (3, ""),
        (4, ""),
        (4, "20 %"),
        (5, ""),
        (5, "3 600,0"),
        (6, "x"),
        (6, "24 7"),
    ],
)
def test_number_of_another_form_is_left_over(place: int, printed: str) -> None:
    assert "KT58" in list_leftovers(vary_row(numbers=change_number(place, printed)))


@pytest.mark.parametrize(
    "warranty",
    [
        "",
        "0",
        "24/12",
    ],
)
def test_warranty_is_returned_as_it_is_printed(warranty: str) -> None:
    item = read_first_item(vary_row(numbers=change_number(6, warranty)))

    assert item.get("warranty", "") == warranty


@pytest.mark.parametrize(
    "sign",
    [
        1,
        -1,
    ],
)
def test_growing_amount_loses_no_row(sign: int) -> None:
    for digits in range(3, 11):
        net = sign * int("1234567890"[:digits]) * 5
        item = read_first_item(make_single_row("1", net, net))

        assert item["net"] == f"{net / 100:.2f}"


@pytest.mark.parametrize(
    "quantity",
    [
        100,
        1000,
        98765,
    ],
)
def test_large_quantity_allows_no_other_net_price(quantity: int) -> None:
    printed = print_amount(quantity * 100).removesuffix(",00")
    net = quantity * 1050
    sums = {"amounts_do_not_add_up"}
    wrong = make_single_row(printed, 1050, net + quantity)

    assert not list_warnings(make_single_row(printed, 1050, net))
    assert set(list_warnings(wrong)) == sums


@pytest.mark.parametrize(
    "rows",
    [
        (KITE, PAGE_BREAK, PRICE_CUT),
        (KITE, PRICE_CUT, PAGE_BREAK),
    ],
)
def test_table_goes_on_below_another_header(rows: tuple[MadeRow | str, ...]) -> None:
    assert read_fields(vary(rows=rows)) == read_fields(vary())


@pytest.mark.parametrize(
    ("left", "top", "text"),
    [
        (16, 326.7, "7"),
        (57, 328, "7"),
        (255, 326.7, "7"),
        (572, 326.7, "7"),
        (45, 316.2, "7"),
        (230, 316.2, "7"),
        (264, 316.2, "7"),
        (60, 350.2, "7"),
        (455, 389.2, "7"),
        (455, 403.4, "7"),
        (15.9, 425, "Paid"),
        (19, 436, "7"),
    ],
)
def test_stray_text_at_the_table_is_never_read(left: float, top: float, text: str) -> None:
    leftovers = list_leftovers(vary(extra=((1, left, top, text),)))

    assert any(text in leftover for leftover in leftovers)


@pytest.mark.parametrize(
    "quantity",
    [
        "1,000",
        "1.000",
        "1000",
    ],
)
def test_ambiguous_quantity_of_a_free_row_is_left_over(quantity: str) -> None:
    zero = "0,00"
    numbers = (quantity, zero, zero, zero, "20", zero, "")
    free = MadeRow(code=("FREE",), numbers=numbers)

    assert quantity in list_leftovers(vary(rows=(KITE, PRICE_CUT, free)))
