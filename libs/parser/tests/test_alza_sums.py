"""Tests of the sums of the documents of alza."""

from dataclasses import replace

import pytest
from alza import CREDIT, KITE, PLAIN, change_number, list_leftovers, list_warnings, read_complete, vary, vary_row
from checks import list_sum_warnings
from made_alza import PRICE_CUT, MadeInvoice, MadeRow

SMALL_NUMBERS = ("1", "-247,50", "-247,50", "-49,50", "20", "-297,00", "")
SMALL_CUT = replace(PRICE_CUT, numbers=SMALL_NUMBERS)
# The sum of these rows is 3 303,00.
UNEVEN = vary(
    rows=(KITE, SMALL_CUT),
    rates=(("20 %", "2 752,50", "550,50"),),
    gross_total="3 303,00 HUF",
)


def find_messages(invoice: MadeInvoice) -> str:
    return "\n".join(list_sum_warnings(read_complete(invoice)))


def test_rounding_to_whole_tens_is_no_contradiction() -> None:
    answer = read_complete(replace(UNEVEN, rounding="-3,00 HUF"))

    expected = {"gross_total": "3303.00", "rounding": "-3.00", "total": "3300.00"}
    assert expected.items() <= answer.data.model_dump(mode="json").items()
    assert answer.warnings == ()


@pytest.mark.parametrize(
    ("rounding", "total", "numbers"),
    [
        ("0,00", "3 300,00", ("3303.00", "3300.00")),
        ("2,00", "3 305,00", ("3300.00", "3305.00")),
        ("7,00", "3 310,00", ("3300.00", "3310.00")),
        ("-3,00", "3 310,00", ("3300.00", "3310.00")),
    ],
)
def test_other_difference_names_both_numbers(rounding: str, total: str, numbers: tuple[str, str]) -> None:
    invoice = replace(UNEVEN, rounding=f"{rounding} HUF", total=f"{total} HUF")
    messages = find_messages(invoice)

    assert all(number in messages for number in numbers)


def test_only_one_currency_is_rounded() -> None:
    invoice = vary(
        rows=UNEVEN.rows,
        rates=UNEVEN.rates,
        gross_total="3 303,00 EUR",
        rounding="-3,00 EUR",
        total="3 300,00 EUR",
        summary_currency="EUR",
    )

    assert "3303.00, but the amount to pay is 3300.00" in find_messages(invoice)


@pytest.mark.parametrize(
    "changes",
    [
        {"total": "3 300,00 EUR"},
        {"summary_currency": "EUR"},
        {"rounding": "0,00 EUR"},
        # This currency has no smaller unit.
        dict.fromkeys(("gross_total", "total"), "3 300,00 JPY") | {"rounding": "0,00 JPY", "summary_currency": "JPY"},
        {"total": "3 300 HUF"},
        {"total": "3 300,00 7 HUF"},
    ],
)
def test_amount_of_another_form_is_left_over(changes: dict[str, str]) -> None:
    assert "Rounding:" in list_leftovers(vary(**changes))


@pytest.mark.parametrize(
    ("place", "printed"),
    [
        (0, "3"),
        (0, "2 000"),
        (1, "1 501,00"),
        (1, "-1 500,00"),
        (2, "3 001,00"),
        (3, "600,01"),
        (4, "25"),
        (5, "3 601,00"),
    ],
)
def test_wrong_number_in_a_row_causes_a_warning(place: int, printed: str) -> None:
    assert "item 1" in find_messages(vary_row(numbers=change_number(place, printed)))


@pytest.mark.parametrize(
    "numbers",
    [
        # The net price and the VAT come from the price with VAT, so four times the unit price is a cent more.
        ("4", "2 252,86", "9 011,43", "450,57", "5", "9 462,00", ""),
        # The VAT is the rounded one of the net price.
        ("3", "33,33", "99,99", "20,00", "20", "119,99", ""),
        # The VAT is a part of the price with VAT, and not the rounded one of the net price.
        ("1", "0,03", "0,03", "0,01", "20", "0,04", ""),
    ],
)
def test_every_usual_rounding_is_right(numbers: tuple[str, ...]) -> None:
    net, vat, rate, gross = numbers[2:6]
    row = replace(KITE, numbers=numbers)
    invoice = vary(
        rows=(row,),
        rates=((f"{rate} %", net, vat),),
        gross_total=f"{gross} EUR",
        rounding="0,00 EUR",
        total=f"{gross} EUR",
        summary_currency="EUR",
    )

    assert list_warnings(invoice) == []


@pytest.mark.parametrize(
    "rates",
    [
        (),
        (("20 %", "-2 750,00", "-550,00"),),
        (("20 %", "2 750,00", "551,00"),),
        (("20 %", "2 751,00", "550,00"),),
        PLAIN.rates * 2,
        (("5 %", "2 750,00", "550,00"),),
    ],
)
def test_wrong_vat_summary_causes_a_warning(rates: tuple[tuple[str, ...], ...]) -> None:
    assert "VAT rate" in find_messages(vary(rates=rates))


def test_vat_summary_of_a_credit_note_can_have_a_minus() -> None:
    answer = read_complete(replace(CREDIT, rates=(("20 %", "-3 000,00", "-600,00"),)))

    assert answer.data.model_dump()["vat_rates_without_sign"] is False
    assert answer.warnings == ()


def test_wrong_vat_summary_of_a_credit_note() -> None:
    summary = ("20 %", "3 000,00", "601,00")

    assert "601.00" in find_messages(replace(CREDIT, rates=(summary,)))


def test_rates_can_have_opposite_signs() -> None:
    fee = MadeRow(numbers=("1", "100,00", "100,00", "5,00", "5", "105,00", ""))
    invoice = replace(
        CREDIT,
        rows=(*CREDIT.rows, fee),
        rates=(("20 %", "3 000,00", "600,00"), ("5 %", "-100,00", "-5,00")),
        gross_total="-3 495,00 EUR",
        rounding="0,00 EUR",
        total="-3 495,00 EUR",
        summary_currency="EUR",
    )

    answer = read_complete(invoice)

    assert answer.data.model_dump()["vat_rates_without_sign"] is True
    assert answer.warnings == ()
