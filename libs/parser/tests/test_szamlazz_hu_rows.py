"""Tests of the rows of the table of szamlazz-hu: which numbers are read, and where one ends."""

from dataclasses import replace
from enum import IntEnum
from operator import itemgetter

import pytest
from made_szamlazz_hu import CODE_ROW, MadeInvoice, MadeRow
from szamlazz_hu import change_number, is_unknown, list_leftovers, list_warnings, read_fields, vary, vary_row

MISTAKE = "amounts_do_not_add_up"


class Column(IntEnum):
    """The places of the numbers of a row."""

    QUANTITY = 0
    PRICE = 1
    NET = 2
    RATE = 3
    VAT = 4
    GROSS = 5


FIRST = MadeRow(numbers=("1 234 pcs", "1 001", "1 235 234", "20%", "247 047", "1 482 281"))
SECOND = MadeRow(numbers=("12 pcs", "100 500", "1 206 000", "5%", "60 300", "1 266 300"))
RATES = (("{rate_line} 20 %:", "247 047"), ("{rate_line} 5 %:", "60 300"))
# Numbers with several groups in every column.
GROUPED = vary(
    rows=(FIRST, SECOND),
    sums=("2 441 234", "307 347", "2 748 581"),
    rates=RATES,
    total="2 748 581 Ft",
)
# The amounts reach into the columns beside them.
TOO_LARGE = MadeRow(
    numbers=("1 234 567 pcs", "1 003 000", "1 238 270 701 000", "5%", "61 913 535 050", "1 300 184 236 050"),
)


def set_number(column: Column, printed: str) -> MadeInvoice:
    """Changes a number of the first row."""
    return vary_row(numbers=change_number(column, printed))


@pytest.mark.parametrize("gap", [None, 0.16, 0.22, 0.4, 0.95])
def test_gap_between_thousands_splits_no_number(gap: float | None) -> None:
    fields = read_fields(replace(GROUPED, gap=gap))
    first, second = fields["items"]
    pick = itemgetter("quantity", "unit_price", "net", "vat", "gross")
    totals = ("net_total", "vat_total", "gross_total", "total")

    assert pick(first) == ("1234", "1001", "1235234", "247047", "1482281")
    assert pick(second) == ("12", "100500", "1206000", "60300", "1266300")
    assert [fields[name] for name in totals] == ["2441234", "307347", "2748581", "2748581"]
    assert [rate["vat"] for rate in fields["vat_rates"]] == ["247047", "60300"]


def test_digits_without_a_gap_are_no_number() -> None:
    assert list_leftovers(replace(GROUPED, gap=0.05))


def test_digits_far_apart_are_no_number() -> None:
    assert is_unknown(replace(GROUPED, gap=1.02))


def test_overlapping_columns_are_leftovers() -> None:
    assert list_leftovers(vary(rows=(TOO_LARGE,)))


@pytest.mark.parametrize(
    ("column", "printed", "name", "number"),
    [
        (Column.QUANTITY, "2", "quantity", "2"),
        (Column.QUANTITY, "2,000 pcs", "quantity", "2.000"),
        (Column.PRICE, "1 370,0000", "unit_price", "1370.0000"),
        (Column.PRICE, "1 370,1667", "unit_price", "1370.1667"),
        (Column.RATE, "20 %", "vat_rate", "20"),
    ],
)
def test_number_is_read(column: Column, printed: str, name: str, number: str) -> None:
    changed = set_number(column, printed)

    assert read_fields(changed)["items"][0][name] == number
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    ("column", "texts"),
    [
        (Column.QUANTITY, ("2 pcs Paid", "2 pcs 7", "2093 pcs", "2.5 pcs", "2 7", "x 2 pcs", "2 pcs: 3")),
        (Column.QUANTITY, ("2\npcs", "2 pcs\n7", "2\n7 pcs")),
        (Column.PRICE, ("1370", "1 37", "1.370", "1 3700", "1 370 Ft", "1 370\n7")),
        (Column.NET, ("2740", "2 740,00", "27 40", "2 740 7", "2 740\n7", "2 5")),
        (Column.RATE, ("20", "trl", "A1", "TRL 7", "200%", "TR\nL")),
        (Column.VAT, ("548 7", "5 48", "548\n7")),
        (Column.GROSS, ("3288", "3 288 Ft", "3 288\n7", "Paid")),
    ],
)
def test_number_with_another_text_is_a_leftover(column: Column, texts: tuple[str, ...]) -> None:
    for printed in texts:
        assert "Paper lantern" in list_leftovers(set_number(column, printed)), printed


@pytest.mark.parametrize("column", [Column.QUANTITY, Column.PRICE])
def test_number_below_a_product_of_zero_is_a_leftover(column: Column) -> None:
    numbers = ["0", "0", "0", "20%", "0", "0"]
    numbers[column] = "1\n500"
    rows = (MadeRow(numbers=tuple(numbers)), CODE_ROW)
    changed = vary(rows=rows, sums=("430", "0", "430"), total="430 Ft")

    assert "500" in " ".join(list_leftovers(changed))


@pytest.mark.parametrize("column", Column)
def test_row_without_a_number_is_no_row(column: Column) -> None:
    assert "Paper lantern" in list_leftovers(set_number(column, ""))


@pytest.mark.parametrize(
    ("column", "texts"),
    [
        (Column.QUANTITY, ("20 pcs", "-2 pcs", "2 093 pcs")),
        (Column.PRICE, ("1 371",)),
        (Column.NET, ("2 741", "-2 740")),
        # A price without decimals is exact, however many pieces there are.
        (Column.QUANTITY, ("2,001 pcs",)),
        (Column.VAT, ("542", "0")),
        (Column.GROSS, ("3 289", "3 740")),
    ],
)
def test_wrong_number_is_a_mistake(column: Column, texts: tuple[str, ...]) -> None:
    for printed in texts:
        assert MISTAKE in list_warnings(set_number(column, printed)), printed


def test_long_name_goes_on() -> None:
    name = ("Paper lantern with a long red", "handle")
    items = read_fields(vary_row(name=name))["items"]

    assert items[0]["name"] == "\n".join(name)


@pytest.mark.parametrize("line", ["7", "Paid", "Payment due: 7"])
def test_text_below_a_name_with_room_is_a_leftover(line: str) -> None:
    changed = vary_row(name=("Paper", line))

    assert line in list_leftovers(changed)
