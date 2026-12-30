"""Checks the amounts of Invoice / Libristo against each other, in both currencies."""

from types import MappingProxyType

import pytest
from libristo import (
    BOTH,
    FOREIGN,
    ORDER,
    PLAIN,
    find_messages,
    list_leftovers,
    list_warnings,
    put,
    read_complete,
    read_fields,
    read_part,
    vary,
    with_item,
)
from made_libristo import LAST_ROWS, MadeSale

EURO = "\N{EURO SIGN}"
NOTHING = ("", "")
# Everything below the table but the total.
WITHOUT_CLOSING = MappingProxyType(
    {
        **dict.fromkeys(("summary", "exchange_date", "exchange_rate"), ""),
        **dict.fromkeys(("summary_header", "rate", "note"), ()),
        **dict.fromkeys(("paid", "due"), NOTHING),
    }
)
MISTAKE = "amounts_do_not_add_up"
RATE = f"0.002431 {EURO} / 1 Ft"
# The field, the place in it and the amount with one wrong digit.
WRONG_DIGITS = (
    ("total", 1, "18 000,01 Ft"),
    ("total", 1, "28 000,00 Ft"),
    ("paid", 1, "-18 100,00 Ft"),
    ("due", 1, "0,01 Ft"),
    ("rate", 1, f"43,77 {EURO}"),
    ("rate", 1, f"53,76 {EURO}"),
    ("rate", 2, f"0,01 {EURO}"),
    ("rate", 3, f"43,75 {EURO}"),
)
OTHER_SUMMARIES = (
    {"summary": "VAT summary in Ft"},
    {"summary": "VAT summary"},
    {"summary_header": ()},
    {"rate": ("0 %", "43,76 Ft", "0,00 Ft", "43,76 Ft")},
    {"rate": ("0 %", f"43,76 {EURO}", "0,00 Ft", f"43,76 {EURO}")},
    {"rate": ("5 %", f"43,76 {EURO}", f"0,00 {EURO}", f"43,76 {EURO}")},
    {"exchange_rate": ""},
    {"exchange_rate": f"0.002431 Ft / 1 {EURO}"},
    {"exchange_rate": f"0,002431 {EURO} / 1 Ft"},
    {"exchange_rate": "0.002431 $ / 1 Ft"},
)


@BOTH
def test_each_amount_has_its_currency(sale: MadeSale) -> None:
    fields = read_fields(sale)
    rows = fields["vat_rates"]
    amounts = {"rate": "0", "net": "43.76", "vat": "0.00", "gross": "43.76"}

    assert fields["currency"] == "HUF"
    assert fields["currency_symbol"] == "Ft"
    assert rows == [{**amounts, "currency": "EUR", "currency_symbol": EURO}]
    assert fields["exchange_rate"] == "0.002431"


@pytest.mark.parametrize(("name", "place", "amount"), WRONG_DIGITS)
def test_wrong_digit_is_reported(name: str, place: int, amount: str) -> None:
    assert MISTAKE in list_warnings(put(PLAIN, name, place, amount))


@pytest.mark.parametrize(("name", "place", "amount"), WRONG_DIGITS)
def test_wrong_digit_in_an_unknown_language(name: str, place: int, amount: str) -> None:
    fields = read_part(put(FOREIGN, name, place, amount))

    assert "total" not in fields
    assert "items" not in fields


@pytest.mark.parametrize("rate", ["0.002432", "0.002421", "0.003431"])
def test_wrong_digit_in_the_exchange_rate(rate: str) -> None:
    sale = vary(exchange_rate=RATE.replace("0.002431", rate))

    assert "The rows in the currency of the VAT summary add up to" in find_messages(read_complete(sale), MISTAKE)


def test_wrong_digit_in_both_amounts_of_a_row() -> None:
    sale = with_item(PLAIN, cells="1|0 %|13 480,51 Ft|13 480,51 Ft")

    assert list_warnings(sale) == [MISTAKE]


@pytest.mark.parametrize("sale", [PLAIN, ORDER])
def test_quantities_and_the_number_of_goods(sale: MadeSale) -> None:
    assert list_warnings(vary(sale, goods="__:5 / Shelf D")) == [MISTAKE]


def test_large_rounding() -> None:
    row = LAST_ROWS[2]._replace(cells="1|0 %|3,75 Ft|3,75 Ft")
    sale = vary(last_rows=(*LAST_ROWS[:2], row))

    assert "The largest rounding to 5 forints" in find_messages(read_complete(sale), MISTAKE)


@pytest.mark.parametrize("changes", OTHER_SUMMARIES)
@BOTH
def test_unclear_summary_is_left(sale: MadeSale, changes: dict[str, object]) -> None:
    fields = read_part(vary(sale, **changes))

    assert "vat_rates" not in fields
    assert "exchange_rate" not in fields


@pytest.mark.parametrize("amount", ["18 000,00", "18 000,00 Paid", "18.000,00 Ft", "18 000 Ft", "18 000,00 Ft 7"])
def test_unclear_total_is_left(amount: str) -> None:
    assert amount in list_leftovers(put(PLAIN, "total", 1, amount))


@pytest.mark.parametrize("name", ["paid", "due"])
@pytest.mark.parametrize("amount", ["0,00", f"0,00 {EURO}", "-0,00 Ft"])
def test_other_currency_is_left(name: str, amount: str) -> None:
    label = getattr(PLAIN, name)[0]

    assert list_leftovers(put(PLAIN, name, 1, amount)) == [label, amount]


@pytest.mark.parametrize("step", [8.25, 9.5])
@BOTH
def test_distances_between_the_lines_of_the_note(sale: MadeSale, step: float) -> None:
    fields = read_fields(vary(sale, note_step=step))

    assert fields["tax_note"].splitlines() == list(sale.note)


def test_unpaid_rest() -> None:
    paid = put(PLAIN, "paid", 1, "-10 000,00 Ft")
    sale = put(paid, "due", 1, "8 000,00 Ft")
    fields = read_fields(sale)

    assert not list_warnings(sale)
    assert fields["paid"] == "-10000.00"
    assert fields["amount_due"] == "8000.00"


def test_exchanged_labels_of_the_totals() -> None:
    paid = put(PLAIN, "paid", 0, "Amount to pay")
    left = list_leftovers(put(paid, "due", 0, "Paid in advance"))

    assert {"Amount to pay", "Paid in advance"} <= set(left)


def test_rate_of_another_day() -> None:
    sale = vary(exchange_date="Exchange rate on 2031.05.07:")

    assert list_warnings(sale) == ["contradictory_date"]


@BOTH
def test_whole_closing_part_missing(sale: MadeSale) -> None:
    bare = vary(sale, **WITHOUT_CLOSING)

    assert list_warnings(bare) == ["part_missing"]
    assert "total" not in read_part(vary(bare, total=NOTHING))
