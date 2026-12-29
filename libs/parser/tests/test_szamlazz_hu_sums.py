"""Tests of the sums, the VAT of each rate and the total of szamlazz-hu."""

import pytest
from made_szamlazz_hu import CODE_ROW, PAGE_BREAK, MadeInvoice, MadeRow
from szamlazz_hu import LANTERN, PLAIN, list_leftovers, list_warnings, read_fields, vary

MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"
RATE = "{rate_line} 20 %:"
VAT_LINE, CODE_LINE = PLAIN.rates


def make_single(price: str, net: str, vat: str, gross: str, symbol: str = "Ft") -> MadeInvoice:
    """Makes a document with one piece of one item."""
    return vary(
        rows=(MadeRow(numbers=("1 pcs", price, net, "20%", vat, gross)),),
        sums=(net, vat, gross),
        rates=((RATE, vat),),
        total=f"{gross} {symbol}",
    )


@pytest.mark.parametrize("place", range(3))
def test_wrong_sum_is_a_mistake(place: int) -> None:
    sums = list(PLAIN.sums)
    sums[place] = "3 199"
    warnings = list_warnings(vary(sums=tuple(sums)))

    assert set(warnings) == {MISTAKE}


@pytest.mark.parametrize("printed", ["3170", "3 170,00", "3 170 7", "3 170\n7", "3\n170", "Paid"])
def test_sum_with_another_text_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(sums=(printed, "548", "3 718")))


@pytest.mark.parametrize(
    ("vat", "gross", "warnings"),
    [
        # The exact VAT is 199.8.
        ("200", "1 199", []),
        ("199", "1 198", [ROUNDING]),
        ("201", "1 200", [MISTAKE]),
        ("198", "1 197", [MISTAKE]),
    ],
)
def test_vat_one_off_is_a_rounding(vat: str, gross: str, warnings: list[str]) -> None:
    assert list_warnings(make_single("999", "999", vat, gross)) == warnings


def test_net_price_of_many_pieces_is_exact() -> None:
    sums = ("7 400", "1 480", "8 880")
    rows = (MadeRow(numbers=("1 000 pcs", "7", "7 400", "20%", "1 480", "8 880")),)

    rates = ((RATE, "1 480"),)
    changed = vary(rows=rows, sums=sums, rates=rates, total="8 880 Ft")

    assert list_warnings(changed) == [MISTAKE]


def test_vat_from_the_exact_price_is_right() -> None:
    assert not list_warnings(make_single("4 871,6667", "4 872", "974", "5 846"))


def test_decimals_are_those_of_the_total() -> None:
    changed = make_single("3 751,0011", "3 751,00", "750,20", "4 501,20", symbol="EUR")
    fields = read_fields(changed)

    assert (fields["total"], fields["currency"]) == ("4501.20", "EUR")
    assert not list_warnings(changed)


def test_total_with_other_decimals_is_no_total() -> None:
    assert "Paper lantern" in list_leftovers(vary(total="3 718,00 Ft"))


def test_discount_is_an_item() -> None:
    discount = MadeRow(numbers=("-1 pcs", "430", "-430", "TRL", "0", "-430"))
    rows = (LANTERN, CODE_ROW, discount)
    changed = vary(rows=rows, sums=("2 740", "548", "3 288"), total="3 288 Ft")

    assert read_fields(changed)["items"][2]["net"] == "-430"
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "total",
    [
        *("3718 Ft", "3 718", "3 718 EUR", "3 718 Ft Paid", "3 718 Paid", "Ft 3 718", "3 718 Ft 7"),
        *("3 718 No$", ".50 Ft", "3 718,5 Ft", "3 718,000 EUR"),
    ],
)
def test_total_with_another_form_is_a_leftover(total: str) -> None:
    assert total in list_leftovers(vary(total=total))


def test_wrong_total_is_a_mistake() -> None:
    assert list_warnings(vary(total="3 719 Ft")) == [MISTAKE]


@pytest.mark.parametrize("symbol", ["$", "XYZ"])
def test_unknown_currency_is_a_warning(symbol: str) -> None:
    assert list_warnings(vary(total=f"3 718 {symbol}")) == ["ambiguous_currency"]


@pytest.mark.parametrize(
    "rates",
    [
        (VAT_LINE,),
        (CODE_LINE,),
        (VAT_LINE, VAT_LINE, CODE_LINE),
        (("{rate_line} 25 %:", "548"), CODE_LINE),
        ((RATE, "548 7"), CODE_LINE),
        (("{rate_line} 20 % Paid:", "548"), CODE_LINE),
        (("Handling 20 %:", "548"), CODE_LINE),
        (VAT_LINE, CODE_LINE, ("Late fee:", "0")),
        (VAT_LINE, ("Paid", "0")),
        (VAT_LINE, ("Trellis: Paid:", "0")),
        (VAT_LINE, ("{total}", "0")),
    ],
)
def test_other_line_at_the_rates_is_a_leftover(rates: tuple[tuple[str, str], ...]) -> None:
    assert list_leftovers(vary(rates=rates))


def test_wrong_vat_of_a_rate_is_a_mistake() -> None:
    rates = ((RATE, "549"), CODE_LINE)

    assert list_warnings(vary(rates=rates)) == [MISTAKE]


def test_missing_vat_of_all_rates_is_a_warning() -> None:
    assert list_warnings(vary(rates=())) == ["part_missing"]


def test_lost_row_is_a_mistake() -> None:
    warnings = list_warnings(vary(rows=(LANTERN, PAGE_BREAK), rates=(VAT_LINE,)))

    assert MISTAKE in warnings
