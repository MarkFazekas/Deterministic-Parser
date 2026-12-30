"""Checks that Invoice / Libristo notices a part that is missing or is something else."""

from typing import TYPE_CHECKING

import pytest
from libristo import BOTH, PLAIN, list_leftovers, list_warnings, put, read_fields, read_part, vary

if TYPE_CHECKING:
    from made_libristo import MadeSale

EURO = "\N{EURO SIGN}"
DOLLARS = ("0 %", "43,76 $", "0,00 $", "43,76 $")
RATE = f"0.002431 {EURO} / 1 Ft"


@pytest.mark.parametrize("name", ["seller", "buyer", "delivery"])
@BOTH
def test_party_without_its_label(sale: MadeSale, name: str) -> None:
    fields = read_part(put(sale, name, 0, ""))

    assert name not in fields


def test_buyer_without_the_column_of_numbers() -> None:
    fields = read_part(vary(buyer_numbers=()))

    assert "buyer" not in fields
    assert "delivery" not in fields


@pytest.mark.parametrize("name", ["recipient", "registration", "carrier"])
def test_missing_line_is_reported(name: str) -> None:
    assert list_warnings(vary(**{name: ""})) == ["part_missing"]


def test_carrier_without_the_line_of_the_goods() -> None:
    assert list_leftovers(vary(goods="", recipient=())) == [PLAIN.carrier]


def test_line_of_the_goods_in_another_form() -> None:
    assert "__:4 Shelf" in list_leftovers(vary(goods="__:4 Shelf"))


def test_recipient_without_its_stroke() -> None:
    assert "Sam Placeholder" in list_leftovers(vary(recipient=("Sam Placeholder",)))


@BOTH
def test_no_total(sale: MadeSale) -> None:
    fields = read_part(vary(sale, total=("", "")))

    assert "total" not in fields
    assert "items" not in fields


def test_summary_in_an_unclear_currency() -> None:
    sale = vary(summary="VAT summary in $", rate=DOLLARS, exchange_rate="0.002431 $ / 1 Ft")
    fields = read_fields(sale)
    rows = fields["vat_rates"]

    assert list_warnings(sale) == ["ambiguous_currency"]
    assert rows[0]["currency_symbol"] == "$"
    assert "currency" not in rows[0]


def test_other_title_of_the_summary() -> None:
    title = f"Levies in {EURO}"

    assert title in list_leftovers(vary(summary=title))


def test_other_label_in_the_summary() -> None:
    assert "Bare" in list_leftovers(put(PLAIN, "summary_header", 1, "Bare"))


@pytest.mark.parametrize("line", ["Exchange rate on 2031.02.30:", "Worth 2031.05.08:", ""])
def test_exchange_rate_without_its_date(line: str) -> None:
    assert RATE in list_leftovers(vary(exchange_date=line))


def test_label_as_the_carrier() -> None:
    label = "Shipping - Amount to pay"
    row = PLAIN.last_rows[0]._replace(names=(label,))

    assert label in list_leftovers(put(PLAIN, "last_rows", 0, row))
