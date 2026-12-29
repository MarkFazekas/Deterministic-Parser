"""Tests of the sums and the total of billzone."""

import pytest
from billzone import GNOME, PLAIN, change, list_leftovers, list_warnings, make_single, read_complete, read_fields, vary
from made_billzone import PAGE_BREAK, STAKE, Lines, MadeInvoice, MadeRow

MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"
FIRST_RATE, SECOND_RATE = PLAIN.rates
WRONG_CENTS = (
    ("73.51", "14.70", "88.21"),
    ("73.50", "14.71", "88.21"),
    ("73.50", "14.70", "88.21"),
)


def list_messages(invoice: MadeInvoice) -> list[str]:
    return [warning.message for warning in read_complete(invoice).warnings]


def test_sums_without_a_rounding_have_no_warning() -> None:
    changed = make_single(GNOME.numbers, FIRST_RATE)

    assert not list_warnings(changed)


def test_rounded_sums_of_a_rate_have_no_warning() -> None:
    # The items add up to 436.50, 21.83 and 458.33, and the page shows 437, 22 and 459.
    assert not list_warnings(PLAIN)


def test_mistake_names_both_numbers() -> None:
    changed = vary(rates=(FIRST_RATE, change(SECOND_RATE, 1, "438")))

    message = "The net amounts of the items with the VAT rate 5% add up to 436.5, but their sum is 438."
    assert message in list_messages(changed)


@pytest.mark.parametrize(
    ("rate", "warnings"),
    [
        # The exact amounts are 10.40, 2.08 and 12.48.
        (("20%", "10", "2", "12"), []),
        (("20%", "11", "2", "13"), [MISTAKE]),
        (("20%", "10", "3", "13"), [MISTAKE]),
        (("20%", "10", "2", "13"), [MISTAKE]),
        (("20%", "10", "2", "11"), [MISTAKE]),
    ],
)
def test_one_more_than_a_rounding_is_a_mistake(rate: tuple[str, ...], warnings: list[str]) -> None:
    changed = make_single(("1", "pcs", "10.40", "10.40", "20%", "2.08", "12.48"), rate)

    assert set(list_warnings(changed)) == set(warnings)


@pytest.mark.parametrize("gross", ["12", "13"])
def test_gross_sum_can_come_from_either_amount(gross: str) -> None:
    numbers = ("1", "pcs", "10.42", "10.42", "20%", "2.08", "12.50")
    changed = make_single(numbers, ("20%", "10", "2", gross))

    # The first is that of the sums, and the second that of the exact amounts.
    assert list_warnings(changed) == {"12": [], "13": [ROUNDING]}[gross]


def test_sums_with_decimals_are_not_rounded() -> None:
    numbers = ("4", "pcs", "18.375", "73.50", "20%", "14.70", "88.20")
    fields = read_fields(make_single(numbers, ("20%", "73.50", "14.70", "88.20"), "EUR"))

    assert (fields["total"], fields["currency"]) == ("88.20", "EUR")
    assert not list_warnings(make_single(numbers, ("20%", "73.50", "14.70", "88.20"), "EUR"))


@pytest.mark.parametrize("wrong", WRONG_CENTS)
def test_wrong_cent_is_a_mistake(wrong: Lines) -> None:
    numbers = ("4", "pcs", "18.375", "73.50", "20%", "14.70", "88.20")

    assert MISTAKE in list_warnings(make_single(numbers, ("20%", *wrong), "EUR"))


@pytest.mark.parametrize("place", range(3))
def test_wrong_sum_is_a_mistake(place: int) -> None:
    sums = change(PLAIN.sums, place, "3,777")
    rate = change(FIRST_RATE, place + 1, "3,777")

    assert MISTAKE in list_warnings(vary(sums=sums))
    assert MISTAKE in list_warnings(vary(rates=(rate, SECOND_RATE)))


def test_wrong_total_is_a_mistake() -> None:
    assert MISTAKE in list_warnings(vary(total="3,748 HUF"))


@pytest.mark.parametrize("rows", [(GNOME,), (GNOME, GNOME, STAKE)])
def test_lost_or_doubled_row_is_noticed(rows: tuple[MadeRow, ...]) -> None:
    rates = PLAIN.rates if len(rows) > 1 else (FIRST_RATE,)

    assert MISTAKE in list_warnings(vary(rows=rows, rates=rates))


def test_lost_page_is_noticed() -> None:
    changed = vary(rows=(GNOME, PAGE_BREAK), rates=(FIRST_RATE,))

    assert MISTAKE in list_warnings(changed)


@pytest.mark.parametrize(
    "rates",
    [
        (FIRST_RATE,),
        (SECOND_RATE,),
        (),
        (FIRST_RATE, SECOND_RATE, ("0%", "0", "0", "0")),
        (FIRST_RATE, FIRST_RATE, SECOND_RATE),
        (FIRST_RATE, ("Late fee", "437", "22", "459")),
        (FIRST_RATE, ("5% (G3)", "437", "22", "459")),
        (FIRST_RATE, ("5% (G2)", "437", "", "459")),
    ],
)
def test_other_rates_than_those_of_the_items(rates: tuple[Lines, ...]) -> None:
    answer = vary(rates=rates)

    if rates:
        assert list_leftovers(answer)
    else:
        assert MISTAKE in list_warnings(answer)


@pytest.mark.parametrize("printed", ["3177", "3,177.00", "3,177 7", "7 3,177", "-3,177", "Paid", ""])
def test_sum_with_another_form_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(sums=change(PLAIN.sums, 0, printed)))


@pytest.mark.parametrize(
    "total",
    [
        *("Paid", "3,747 EUR", "3,747", "3747 HUF", "3,747 XQZ", "HUF 3,747", "3,747 HUF Paid", "3,747 HUF 7"),
        *("3,747 Ft", "3,747.5 HUF", "3,747.000 HUF", "-3,747 HUF", "3 747 HUF", "$3,747 HUF", "3,747HUF"),
    ],
)
def test_total_with_another_form_is_a_leftover(total: str) -> None:
    assert total in list_leftovers(vary(total=total))


def test_other_currency_above_amounts_is_a_leftover() -> None:
    assert set(list_leftovers(vary(currency="EUR"))) == {"(EUR)"}


@pytest.mark.parametrize("shift", [-8, 5, 12])
def test_sums_at_another_place_are_leftovers(shift: float) -> None:
    assert list_leftovers(vary(sums_shift=shift))


@pytest.mark.parametrize(
    ("left", "baseline"),
    [
        (560, 490),
        (348, 510),
        (450, 510),
        (400, 470.5),
        (355, 433),
        (355, 447),
        (560, 459),
        (480, 480),
        (21.5, 420),
        (21.5, 480),
        (348, 640),
        (200, 470),
        (480, 424),
        (380, 418),
    ],
)
@pytest.mark.parametrize("text", ["Paid", "7"])
def test_stray_text_at_the_sums_is_a_leftover(left: float, baseline: float, text: str) -> None:
    list_leftovers(vary(extra=((1, left, baseline, text, 7),)))
