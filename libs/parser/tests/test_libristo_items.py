"""Checks the items of Invoice / Libristo."""

import pytest
from libristo import (
    BOTH,
    PLAIN,
    find_messages,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    with_item,
)
from made_libristo import ITEMS, MadeSale

CODE = "9790000004818"
NAME = "The Lantern Maker of Nowhere"
ROW = f"{NAME} {CODE}"
# The two parts of a code, which stand on two lines.
BROKEN_CODES = (("All Winter Nights LEAF-", "0063-196"), ("Winter Nights 979-0-0000-", "0481-8"))


@BOTH
def test_codes_are_split_from_names(sale: MadeSale) -> None:
    items = read_fields(sale)["items"]

    assert [(item["name"], item["code"]) for item in items] == [
        ("The Lantern Maker of Nowhere", CODE),
        ("A Short History of Paper Boats, Kites and All Other Things That Can Ever\nFloat", "9790000004825"),
        ("Volume 3: The Quiet Harbour", "9790000004832"),
    ]


@BOTH
def test_code_alone_on_the_second_line(sale: MadeSale) -> None:
    name = "The Lantern Maker of Nowhere and the Longest of All Winter Nights at"
    fields = read_fields(with_item(sale, names=(name, "")))
    items = fields["items"]

    assert items[0]["name"] == name
    assert items[0]["code"] == CODE


@pytest.mark.parametrize(("end", "code"), BROKEN_CODES)
@BOTH
def test_code_that_breaks_at_its_hyphen(sale: MadeSale, end: str, code: str) -> None:
    name = f"The Lantern Maker of Nowhere and the Longest of {end}"
    left = list_leftovers(with_item(sale, names=(name, ""), code=code))

    assert name in left
    assert code in left


@BOTH
def test_name_that_breaks_at_a_hyphen(sale: MadeSale) -> None:
    names = ("The Lantern Maker of Nowhere and the Longest of Winter Nights for half-", "awake readers")
    fields = read_fields(with_item(sale, names=names))
    items = fields["items"]

    assert items[0]["name"].splitlines() == list(names)
    assert items[0]["code"] == CODE


@pytest.mark.parametrize("name", ["The Lantern Year 1984", "Lantern Songs ABC-7"])
def test_last_word_in_the_usual_size_is_no_code(name: str) -> None:
    fields = read_fields(with_item(PLAIN, names=(name,), code=""))
    items = fields["items"]

    assert items[0]["name"] == name
    assert "code" not in items[0]


@pytest.mark.parametrize("code", ["0000004812", "000000488X"])
def test_older_book_number(code: str) -> None:
    sale = with_item(PLAIN, code=code)
    fields = read_fields(sale)

    assert list_warnings(sale) == []
    assert fields["items"][0]["code"] == code


@pytest.mark.parametrize("code", ["9790000004819", "0000004813", "000000482X"])
def test_wrong_digit_in_a_book_number(code: str) -> None:
    answer = read_complete(with_item(PLAIN, code=code))

    assert "its check digit is wrong" in find_messages(answer, "unusual_number")


@pytest.mark.parametrize("code", ["979000000481", "97900000048181", "00000048127"])
def test_other_length_of_a_book_number(code: str) -> None:
    answer = read_complete(with_item(PLAIN, code=code))

    assert "does not have the usual form" in find_messages(answer, "unusual_number")


def test_long_number_in_a_name() -> None:
    sale = with_item(PLAIN, names=(f"Lantern Songs {CODE}",), code="")

    assert list_warnings(sale) == ["unusual_number"]


@pytest.mark.parametrize("code", ["Paid", "2031.05.08"])
def test_larger_end_of_another_word(code: str) -> None:
    sale = with_item(PLAIN, code=code)

    assert f"{NAME} {code}" in list_leftovers(sale)


@pytest.mark.parametrize("quantity", ["1,000", "1.000", "1000", "-1", "Paid"])
def test_other_quantity_is_left(quantity: str) -> None:
    cells = ITEMS[0].cells.replace("1|", f"{quantity}|", 1)

    assert quantity in list_leftovers(with_item(PLAIN, cells=cells))


@pytest.mark.parametrize(
    "cells",
    [
        "1|5 %|13 480,50 Ft|13 480,50 Ft",
        "1|0 %|6 740,25 Ft|13 480,50 Ft",
        "1|0 %|13 480,50 \N{EURO SIGN}|13 480,50 \N{EURO SIGN}",
        "1|0 %|13 480,50|13 480,50",
        "1|0 %||13 480,50 Ft",
        "|0 %|13 480,50 Ft|13 480,50 Ft",
    ],
)
@BOTH
def test_unclear_row_is_left(sale: MadeSale, cells: str) -> None:
    assert ROW in list_leftovers(with_item(sale, cells=cells))


@pytest.mark.parametrize("name", ["Cancelled", "Order cancelled", "Void"])
def test_state_in_a_name(name: str) -> None:
    assert list_warnings(with_item(PLAIN, names=(name,))) == ["unknown_message"]


def test_label_in_a_name() -> None:
    left = list_leftovers(with_item(PLAIN, names=("Amount to pay",)))

    assert f"Amount to pay {CODE}" in left


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("7,00", "7.00"),
        ("700 000,00", "700000.00"),
        ("-7 000 000,00", "-7000000.00"),
        ("123 456 789,05", "123456789.05"),
        ("-123 456 789,05", "-123456789.05"),
    ],
)
def test_large_amount(amount: str, expected: str) -> None:
    fields = read_fields(with_item(PLAIN, cells=f"1|0 %|{amount} Ft|{amount} Ft"))
    items = fields["items"]

    assert items[0]["amount"] == expected


@pytest.mark.parametrize("amount", ["1 234 567 890,50", "123 456 789 012,50"])
def test_columns_that_touch(amount: str) -> None:
    cells = f"1|0 %|{amount} Ft|{amount} Ft"

    assert ROW in list_leftovers(with_item(PLAIN, cells=cells))
